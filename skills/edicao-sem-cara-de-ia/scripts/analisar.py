"""Prepara a gravação. Uso:
  analisar.py fala <video|audio> <saida.json>       palavras com tempo + pausas
  analisar.py cortar <video> <cortes.json> <saida.mp4> [palavras.json]
        cortes.json = [[inicio, fim], ...] trechos a MANTER. Reescreve palavras.json no tempo novo.
  analisar.py batida <musica> <saida.json>          andamento e tempos de cada batida
  analisar.py quadros <video> <pasta>               quadros JPEG para usar com c.video()
"""
import json, subprocess, sys, tarfile, urllib.request
from pathlib import Path
import numpy as np

NOME = 'sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8'  # reconhece português e devolve o tempo das palavras
URL = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NOME}.tar.bz2'


def ler(p, sr):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                                        capture_output=True, check=True).stdout, np.float32)


def fala(src, out):
    try: import sherpa_onnx as so
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', 'sherpa-onnx'], check=True)
        import sherpa_onnx as so
    base = Path.home() / '.cache/edicao'; d = base / NOME
    if not (d / 'tokens.txt').exists():
        base.mkdir(parents=True, exist_ok=True); print('baixando o modelo de fala (só na primeira vez)', file=sys.stderr)
        urllib.request.urlretrieve(URL, base / 'm.tar.bz2')
        with tarfile.open(base / 'm.tar.bz2') as t: t.extractall(base, filter='data')
        (base / 'm.tar.bz2').unlink()
    rec = so.OfflineRecognizer.from_transducer(encoder=str(d / 'encoder.int8.onnx'), decoder=str(d / 'decoder.int8.onnx'),
        joiner=str(d / 'joiner.int8.onnx'), tokens=str(d / 'tokens.txt'), num_threads=2, model_type='nemo_transducer')
    x = ler(src, 16000); passo = 160; n = len(x) // passo
    db = 20 * np.log10(np.sqrt((x[:n * passo].reshape(n, passo) ** 2).mean(1)) + 1e-6)
    db = np.convolve(db, np.ones(5) / 5, 'same'); piso, topo = np.percentile(db, 5), np.percentile(db, 95)
    quieto = db < min(topo - 18, piso + max(6, (topo - piso) * .25))
    pausas, i = [], 0
    while i < n:
        if quieto[i]:
            j = i
            while j < n and quieto[j]: j += 1
            if j - i >= 25: pausas.append([round(i / 100, 2), round(j / 100, 2)])
            i = j
        else: i += 1
    # janelas de até 60 s, cortadas no meio de uma pausa
    dur, lim, a = len(x) / 16000, [], 0.
    while dur - a > 60:
        p = [(s + e) / 2 for s, e in pausas if a + 20 < (s + e) / 2 < a + 60]; b = p[-1] if p else a + 60
        lim.append((a, b)); a = b
    lim.append((a, dur))

    def ouvir(a, b):
        st = rec.create_stream(); st.accept_waveform(16000, np.concatenate([x[int(a * 16000):int(b * 16000)], np.zeros(8000, np.float32)]))
        rec.decode_stream(st); r, pal = st.result, []
        for tk, t in zip(r.tokens, r.timestamps):
            novo = tk[:1] in ' ▁' or not pal; tk = tk.lstrip(' ▁')
            if novo and tk and tk not in '.,?!;:': pal.append({'p': tk, 't': round(a + t, 2), 'f': round(a + t + .08, 2)})
            elif pal: pal[-1]['p'] += tk; pal[-1]['f'] = round(a + t + .08, 2)
        return pal

    pal = [w for a, b in lim for w in ouvir(a, b)]
    # o modelo às vezes pula uma frase: onde há voz e nenhuma palavra, ouve de novo só aquele trecho
    ini = 0.; surdos = []
    for s, e in pausas + [[dur, dur]]:
        if s - ini > .9 and not any(ini - .15 <= w['t'] < s for w in pal):
            nova = ouvir(max(0, ini - .15), min(dur, s + .15)); pal += nova
            if not nova: surdos.append([ini, s])
        ini = e
    pal.sort(key=lambda w: w['t'])
    if surdos: print('ATENÇÃO, voz sem texto em:', surdos)
    for k, w in enumerate(pal):
        if k + 1 < len(pal): w['f'] = round(min(pal[k + 1]['t'], w['f'] + .2), 2)
    Path(out).write_text(json.dumps({'duracao': round(dur, 2), 'palavras': pal, 'pausas': pausas}, ensure_ascii=False, indent=0))
    print(' '.join(f"[{w['t']:.2f}]{w['p']}" for w in pal)); print('pausas:', pausas)


def cortar(src, lista, out, palavras=None):
    c = json.loads(Path(lista).read_text()); assert all(b > a for a, b in c), 'trecho com fim antes do início'
    f = ''.join(f'[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,'
                f'afade=t=out:st={max(0, b - a - .012):.3f}:d=0.012[a{i}];' for i, (a, b) in enumerate(c))
    f += ''.join(f'[v{i}][a{i}]' for i in range(len(c))) + f'concat=n={len(c)}:v=1:a=1[cv][a];[cv]fps=30,format=yuv420p[v]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', f, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264',
                    '-crf', '16', '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '256k', out], check=True)
    if palavras:
        j = json.loads(Path(palavras).read_text()); novo, base = [], 0.
        for a, b in c:
            novo += [{**w, 't': round(w['t'] - a + base, 2), 'f': round(min(w['f'], b) - a + base, 2)} for w in j['palavras'] if a - .05 <= w['t'] < b]
            base += b - a
        d = Path(out).with_suffix('.json'); d.write_text(json.dumps({'duracao': round(base, 2), 'palavras': novo}, ensure_ascii=False, indent=0)); print(d)
    print(out)


def batida(src, out):
    sr, h = 22050, 256; x = ler(src, sr); fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::h] * np.hanning(1024)
    m = np.log1p(50 * np.abs(np.fft.rfft(fr, axis=1))); o = np.maximum(0, np.diff(m, axis=0)).sum(1)
    o = np.maximum(0, o - np.convolve(o, np.ones(43) / 43, 'same')); o /= o.std() + 1e-9; q = sr / h
    ks = np.arange(int(q * 60 / 180), int(q * 60 / 60) + 1); ac = np.array([(o[:-k] * o[k:]).mean() for k in ks])
    k0 = ks[np.argmax(ac * np.exp(-.5 * (np.log2(q * 60 / ks / 118) / .9) ** 2))]
    s, ant = o.copy(), np.full(len(o), -1)  # programação dinâmica: batidas fortes e regulares
    for i in range(2 * k0, len(o)):
        j = np.arange(i - 2 * k0, i - k0 // 2); v = s[j] - 6 * np.log((i - j) / k0) ** 2; b = np.argmax(v); s[i] = o[i] + v[b]; ant[i] = j[b]
    i = len(s) - k0 + int(np.argmax(s[-k0:])); bt = []
    while i >= 0: bt.append(round(float(i + 1) * h / sr + 512 / sr, 3)); i = ant[i]
    bt = bt[::-1]; bpm = 60 / float(np.median(np.diff(bt)))
    Path(out).write_text(json.dumps({'bpm': round(bpm, 1), 'batidas': bt})); print('bpm', round(bpm, 1), 'primeiras', [float(b) for b in bt[:8]])


def quadros(src, pasta):
    Path(pasta).mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920',
                    '-q:v', '3', f'{pasta}/%05d.jpg'], check=True)
    print(pasta, len(list(Path(pasta).glob('*.jpg'))), 'quadros')


if __name__ == '__main__':
    fs = {'fala': fala, 'cortar': cortar, 'batida': batida, 'quadros': quadros}
    if len(sys.argv) < 4 or sys.argv[1] not in fs: sys.exit(__doc__)
    fs[sys.argv[1]](*sys.argv[2:])
