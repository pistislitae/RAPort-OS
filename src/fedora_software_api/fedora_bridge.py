"""Process-local bridge to native Fedora system Python/RPM/DNF, not copied Ubuntu code."""
import json,os,re,subprocess
from functools import lru_cache
BACKEND='/usr/libexec/desert-fedora-package-backend'
TRANSACTION='/usr/libexec/desert-fedora-package-transaction'

def clean_env():
    return {k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','LD_'))}

def query(op,*args):
    p=subprocess.run([BACKEND,op,*args],env=clean_env(),capture_output=True,text=True,timeout=100)
    if p.returncode:raise RuntimeError('Native Fedora backend failed: '+p.stderr[-3000:])
    result=json.loads(p.stdout)
    return result

@lru_cache(maxsize=2048)
def version_compare(a,b):return int(query('compare',str(a),str(b)))

def translate(args,shell=False):
    # The original UI still owns its dialogs and callbacks. Only executable vectors
    # for the documented package backend are routed to a real native DNF helper.
    if isinstance(args,(str,bytes)):
        if any(x in str(args) for x in ['apt-get','dpkg','add-apt-repository']):raise ValueError('Unverified shell package command blocked; native argument vector required')
        return args
    words=list(args);prefix=[]
    if not words:return args
    if os.path.basename(str(words[0]))=='pkexec':prefix=[words.pop(0)]
    if not words:return args
    program=os.path.basename(str(words[0]))
    if program in ['apt-get','apt']:
        if shell:raise ValueError('Shell package transactions are not supported')
        # Use the same validated plan as the actual privileged helper, before any
        # PolicyKit prompt. Native helper validates again after authentication.
        query('transaction-plan',*words[1:])
        return prefix+[TRANSACTION,*words[1:]]
    if program in ['sh','bash','dash','sudo','env'] and any(re.search(r'\b(apt-get|dpkg|add-apt-repository)\b',str(x)) for x in words[1:]):
        raise ValueError('Nested/shell Debian backend command blocked; verified native vector required')
    if program in ['dpkg','add-apt-repository']:
        raise ValueError('Debian transaction/repository operation needs a verified Fedora mapping; blocked, not reported successful')
    return args
