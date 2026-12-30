"""Makes the version that needs no Python: python tools/build_exe.py OUTPUT_FOLDER
Needs PyInstaller, wxPython and numpy (best in an environment of their own). Result: OUTPUT_FOLDER/Wildcard Atlas and a zip of it."""
import glob, os, shutil, subprocess, sys, sysconfig
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, here); from atlas import __version__ as V
out = os.path.abspath(sys.argv[1]); work = os.path.join(out, 'work'); os.makedirs(work, exist_ok=True); done = os.path.join(out, 'Wildcard Atlas'); n = ', '.join((V.split('.')+['0', '0', '0'])[:4])
info = os.path.join(work, 'version.txt'); open(info, 'w').write('''VSVersionInfo(ffi=FixedFileInfo(filevers=(%s), prodvers=(%s)), kids=[StringFileInfo([StringTable('040904B0', [StringStruct('FileDescription', 'Wildcard Atlas'), StringStruct('ProductName', 'Wildcard Atlas'), StringStruct('FileVersion', '%s'), StringStruct('ProductVersion', '%s'), StringStruct('LegalCopyright', 'MIT licence. Unofficial fan tool.')])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])''' % (n, n, V, V))
own = os.path.join(done, 'settings.json'); kept = open(own, 'rb').read() if os.path.exists(own) else None  # the settings of someone who uses this folder
if os.path.isdir(done): shutil.rmtree(done)
skip = [x for m in ('tkinter', 'unittest', 'pydoc', 'sqlite3', 'wx.html2', 'wx.lib', 'wx.tools', 'numpy.f2py', 'numpy.testing', 'numpy.distutils') for x in ('--exclude-module', m)]
subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--onedir', '--noupx', '--log-level', 'WARN', '--name', 'Wildcard Atlas', '--version-file', info, '--paths', here, '--add-data', os.path.join(here, 'atlas', 'data', '*.json')+os.pathsep+'atlas/data',
    '--hidden-import', 'atlas.triple', '--hidden-import', 'atlas.skills', *skip, '--distpath', out, '--workpath', work, '--specpath', work, os.path.join(here, 'Wildcard Atlas.pyw')], check=True)
shutil.copy(os.path.join(here, 'README.txt'), done); shutil.copy(os.path.join(here, 'LICENSE'), os.path.join(done, 'LICENSE.txt')); L = os.path.join(done, 'licences of other parts'); os.makedirs(L)
lib = sysconfig.get_paths()['purelib']; py = os.path.join(sys.base_prefix, 'LICENSE.txt'); os.path.exists(py) and shutil.copy(py, os.path.join(L, 'Python.txt'))
for name in ('wxpython', 'numpy'):
    F = [f for f in glob.glob(os.path.join(lib, '*.dist-info', '**', '*'), recursive=True) if os.path.isfile(f) and name in os.path.relpath(f, lib).lower().split(os.sep)[0] and 'licen' in os.path.basename(f).lower()]
    for k, f in enumerate(F): shutil.copy(f, os.path.join(L, name+(' %d' % (k+1) if k else '')+'.txt'))
z = shutil.make_archive(os.path.join(out, 'Wildcard-Atlas-%s-Windows' % V), 'zip', out, 'Wildcard Atlas'); print('made', z, '%.1f MB' % (os.path.getsize(z)/1e6))
if kept is not None: open(own, 'wb').write(kept)  # back in place, but not in the zip
