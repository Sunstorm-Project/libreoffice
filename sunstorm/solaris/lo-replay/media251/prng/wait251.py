# SPDX-License-Identifier: MPL-2.0
"""Avoid polling while a Solaris gatherer already has the work in flight."""
from hashlib import sha256
from pathlib import Path
import sys

original = '5cb6a871c9ece5775bf3aa627b10bb5726d062e7f4e835e28d2f63154bc17412'
before = '      timeout.tv_usec = 1;'
after = '''      /* The pipe and client sockets are in the select sets. While a
       * gatherer is outstanding, let readiness wake us. Bound the wait
       * for SIGCHLD races after EOF. Do not delay a serviceable client
       * or the start of the next gatherer. */
      timeout.tv_usec = ((gather_fd != -1 || gatherer_pid > 0) &&
                         !(entropy_required && rand_pool() > 0)) ? 50000 : 1;'''


def edit(source):
    if sha256(source).hexdigest() != original or source.count(before.encode()) != 1:
        raise ValueError('review the Solaris server loop before applying its wait policy')
    return source.replace(before.encode(), after.encode())


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_bytes(edit(path.read_bytes()))
