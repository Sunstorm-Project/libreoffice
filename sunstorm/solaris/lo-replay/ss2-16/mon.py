import socket,sys,time,re
s=socket.socket(socket.AF_UNIX);s.connect(sys.argv[1]+'/monitor')
s.recv(8192)
s.sendall((sys.argv[2]+'\n').encode());time.sleep(.6)
print(re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',s.recv(65536).decode(errors='replace'))[-500:])
