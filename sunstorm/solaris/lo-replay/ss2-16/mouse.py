import socket,time,sys
import os
clock = os.environ.get('SST251_FRAME_PATH')
if clock:
    from pathlib import Path
    import frame_clock251 as frames

s=socket.socket(socket.AF_UNIX)
s.connect(sys.argv[1]+'/monitor')
if clock:
    s.settimeout(12)
    frames.receive(s)
    prior = frames.capture(s,sys.argv[1])[2]
else:
    s.recv(8192)
for cmd in sys.argv[2:]+['screendump screen.ppm']:
 if cmd.startswith('wait'):
    if clock:
        frames.initial(s,sys.argv[1],Path(clock),start,float(cmd[4:]),prior)
    else:
        time.sleep(float(cmd[4:]))
 else:
    if clock:
        start = time.monotonic_ns()
    s.sendall((cmd+'\n').encode())
    time.sleep(.25)
    if clock:
        frames.receive(s)
    else:
        s.recv(65536)
