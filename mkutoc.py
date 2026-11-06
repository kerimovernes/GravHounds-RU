import struct,sys,zlib
def empty_utoc(cid=0x52555F4C4F435F31):
    h=bytearray(144)
    h[:16]=b'-==--==--==--==-'; h[16]=8
    struct.pack_into('<9I',h,20,144,0,0,12,0,32,65536,0,1)
    struct.pack_into('<Q',h,56,cid)
    struct.pack_into('<Q',h,88,0x80000000)
    return bytes(h)
if __name__=='__main__':
    open(sys.argv[1]+'.utoc','wb').write(empty_utoc()); open(sys.argv[1]+'.ucas','wb').close()
