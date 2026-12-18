import socket,time,sys
s=socket.socket(socket.AF_UNIX)
s.connect(sys.argv[1]+'/monitor')
s.recv(8192)
for cmd in sys.argv[2:]+['screendump screen.ppm']:
 if cmd.startswith('wait'):
    time.sleep(float(cmd[4:]))
 else:
    s.sendall((cmd+'\n').encode())
    time.sleep(.25)
    s.recv(65536)
