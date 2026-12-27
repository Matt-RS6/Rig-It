import socket, struct, fcntl
s = socket.socket(); f = struct.pack('16sH14x', b'lo', 0x1 | 0x8 | 0x1000); fcntl.ioctl(s, 0x8914, f); print('lo up; devices:', [n for _, n in socket.if_nameindex()])
