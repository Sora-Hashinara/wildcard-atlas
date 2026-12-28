"""Where the extracted game tables are: given on the command line, or in an environment variable."""
import os, sys
def folder(name):
    p = sys.argv[1] if len(sys.argv) > 1 else os.environ.get(name)
    if not p or not os.path.isdir(p): sys.exit('Give the folder with the extracted tables: python %s FOLDER   (or set %s)' % (os.path.basename(sys.argv[0]), name))
    return p.replace('\\', '/').rstrip('/')
