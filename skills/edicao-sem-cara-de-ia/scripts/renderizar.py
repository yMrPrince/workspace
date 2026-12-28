"""Uso:
  renderizar.py <projeto> --quadros 0.5,2,4.1        folha.jpg para conferir antes
  renderizar.py <projeto> [--voz v.wav] [--musica m.mp3] [--saida video.mp4]
  renderizar.py <projeto> --so-som ...               troca o áudio sem redesenhar
"""
import argparse, functools, http.server, os, subprocess, threading, wave
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

SR, FPS = 48000, 30
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('projeto'); ap.add_argument('--quadros'); ap.add_argument('--voz'); ap.add_argument('--musica')
ap.add_argument('--saida', default='video.mp4'); ap.add_argument('--so-som', action='store_true')
a = ap.parse_args(); P = Path(a.projeto).resolve(); os.chdir(P)


class Mudo(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass


def som(tipo):
    """Efeitos sintetizados: livres de direitos."""
    r = np.random.default_rng(7)
    n = int({'tique': .06, 'sopro': .55, 'impacto': .9, 'brilho': 1.1}[tipo] * SR); t = np.arange(n) / SR
    if tipo == 'tique': x = np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 110) * .35
    elif tipo == 'impacto': x = np.sin(2 * np.pi * (46 * t + 9 * (1 - np.exp(-t * 18)))) * np.exp(-t * 5.5) * .9
    elif tipo == 'brilho': x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (3 + i)) for i, f in enumerate((1318, 1976, 2637))) * .09
    else:
        b = r.standard_normal(n); x = np.zeros(n); y = 0.
        k = .02 + .16 * np.sin(np.pi * t / t[-1]) ** 2
        for i in range(n): y += k[i] * (b[i] - y); x[i] = y
        x *= np.sin(np.pi * t / t[-1]) ** 2 * .9
    x[-200:] *= np.linspace(1, 0, 200)
    return x


def trilha(eventos, dur):
    x = np.zeros(int((dur + 1.5) * SR))
    for e in eventos:
        s, i = som(e['tipo']), max(0, int(e['t'] * SR)); s = s[:len(x) - i]; x[i:i + len(s)] += s
    x = x[:int(dur * SR)]; x = np.tanh(x)
    with wave.open('efeitos.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32000).astype('<i2').tobytes())


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Mudo, directory=str(P)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 1080, 'height': 1920}); erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.goto(f'http://127.0.0.1:{srv.server_port}/index.html', wait_until='networkidle')
    if erros: raise SystemExit('Erro na página: ' + ' | '.join(erros))
    pg.evaluate('window.pronto'); dur = pg.evaluate('window.DUR'); ev = pg.evaluate('window.sons()')
    foto = lambda t: (pg.evaluate('t=>window.seek(t)', t), pg.screenshot(type='jpeg', quality=92))[1]
    if a.quadros:
        ts = [float(x) for x in a.quadros.split(',')]; col = min(6, len(ts))
        f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-i', '-', '-vf',
                              f'scale=360:-1,tile={col}x{-(-len(ts) // col)}:padding=6:color=red', '-frames:v', '1', 'folha.jpg'], stdin=subprocess.PIPE)
        for t in ts: f.stdin.write(foto(t))
        f.stdin.close(); f.wait(); print(P / 'folha.jpg'); b.close(); raise SystemExit
    if not a.so_som:
        f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                              '-vf', 'scale=out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast',
                              '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', 'mudo.tmp.mp4'], stdin=subprocess.PIPE)
        for i in range(round(dur * FPS)): f.stdin.write(foto(i / FPS))
        f.stdin.close()
        if f.wait(): raise SystemExit('ffmpeg falhou')
        os.replace('mudo.tmp.mp4', 'mudo.mp4')
    b.close()
trilha(ev, dur)
ent, fil, mixes = ['-i', 'mudo.mp4', '-i', 'efeitos.wav'], [], ['[fx]']
fil.append(f"[1]volume={'0.5' if a.voz else '0.9'}[fx]"); k = 2
if a.voz:
    ent += ['-i', a.voz]; fil.append(f'[{k}]aresample=48000,loudnorm=I=-15:TP=-1.5,asplit[vz][ch]'); mixes.append('[vz]'); k += 1
if a.musica:
    ent += ['-stream_loop', '-1', '-i', a.musica]; fil.append(f'[{k}]aresample=48000,volume=0.28[mu]')
    if a.voz: fil.append('[mu][ch]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[md]'); mixes.append('[md]')
    else: mixes.append('[mu]')
elif a.voz: fil.append('[ch]anullsink')
fil.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=longest,alimiter=limit=0.9,apad,atrim=0:{dur}[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex', ';'.join(fil), '-map', '0:v', '-map', '[a]', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k', '-t', str(dur), '-movflags', '+faststart', a.saida], check=True)
print(P / a.saida, f'{dur:.1f}s', 'sons:', len(ev))
