# SPDX-License-Identifier: MPL-2.0
"""Exercise the actual select timeout block on every scheduling state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import runpy
import sys
import tarfile

ops = runpy.run_path(str(Path(__file__).with_name('wait251.py')))
with tarfile.open(sys.argv[1]) as archive:
    control = archive.extractfile('serverloop.c').read()
trial = ops['edit'](control)
assert trial.replace(ops['after'].encode(),ops['before'].encode()) == control
for bad in (control+b' ',trial):
    try:
        ops['edit'](bad)
    except ValueError:
        continue
    raise AssertionError('accepted unreviewed input')


def block(source):
    text = source.decode()
    start = text.index('    if (first_gather ||')
    return text[start:text.index('    num = select(',start)]


with TemporaryDirectory() as temp:
    root = Path(temp)
    code = r"""
#include <assert.h>
#include <sys/time.h>
#define ENTROPY_THRESHOLD 2
#define rand_pool() pool
static long delay(int first_gather,int pool,int entropy_required,int gather_fd,int gatherer_pid,int patched) {
    int seed_stat_interval=17,seed_ext_interval=11;
    struct timeval timeout;
    if (patched) {
    TRIAL
    } else {
    CONTROL
    }
    return timeout.tv_sec*1000000L+timeout.tv_usec;
}
int main(void) {
    int changes=0;
    for(int first=0;first<=1;first++)
    for(int pool=0;pool<=3;pool++)
    for(int client=0;client<=1;client++)
    for(int fd=-1;fd<=3;fd+=4)
    for(int pid=-1;pid<=12;pid+=13) {
        long a=delay(first,pool,client,fd,pid,0);
        long b=delay(first,pool,client,fd,pid,1);
        if ((first || pool<2) && (fd>=0 || pid>0) && !(client && pool)) {
            assert(a==1 && b==50000);
            changes++;
        } else assert(a==b);
    }
    assert(changes==24);
}
"""
    (root/'check.c').write_text(code.replace('TRIAL',block(trial)).replace('CONTROL',block(control)))
    run(['cc','-std=c99','-Wall','-Wextra','-Werror','check.c','-o','check'],cwd=root,check=True)
    run([root/'check'],cwd=root,check=True)
print('64 scheduling states matched, including active pipes, EOF, new jobs and waiting clients')
