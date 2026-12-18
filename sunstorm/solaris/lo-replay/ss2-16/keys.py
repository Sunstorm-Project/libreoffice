import socket,sys,time
s=socket.socket(socket.AF_UNIX)
s.connect(sys.argv[1]+'/monitor')
s.recv(4096)
k={' ':'spc','/':'slash','.':'dot',';':'semicolon','-':'minus',':':'shift-semicolon','_':'shift-minus','=':'equal','|':'shift-backslash','>':'shift-dot','&':'shift-7','!':'shift-1','$':'shift-4','*':'shift-8','\n':'ret'}
for c in sys.argv[2]:
    key=k.get(c, 'shift-'+c.lower() if c.isupper() else c)
    s.sendall(('sendkey '+key+' 45\n').encode())
    time.sleep(.115)
    s.recv(65536)
time.sleep(float(sys.argv[3]))
s.sendall(b'screendump screen.ppm\n')
time.sleep(.5)
