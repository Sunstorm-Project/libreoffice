import socket,sys,time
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
    s.recv(4096)
k={' ':'spc','/':'slash','.':'dot',';':'semicolon','-':'minus',':':'shift-semicolon','_':'shift-minus','=':'equal','|':'shift-backslash','>':'shift-dot','&':'shift-7','!':'shift-1','$':'shift-4','*':'shift-8','\n':'ret'}
for c in sys.argv[2]:
    key=k.get(c, 'shift-'+c.lower() if c.isupper() else c)
    if clock:
        start = time.monotonic_ns()
    s.sendall(('sendkey '+key+' 45\n').encode())
    time.sleep(.115)
    if clock:
        frames.receive(s)
    else:
        s.recv(65536)
if clock:
    frames.initial(s,sys.argv[1],Path(clock),start,float(sys.argv[3]),prior)
else:
    time.sleep(float(sys.argv[3]))
s.sendall(b'screendump screen.ppm\n')
time.sleep(.5)
