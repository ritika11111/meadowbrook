import zlib, struct
def read_png(path):
    data = open(path,'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8; idat = b''; plte = None; trns = None
    while pos < len(data):
        ln, = struct.unpack('>I', data[pos:pos+4]); typ = data[pos+4:pos+8]; body = data[pos+8:pos+8+ln]; pos += 12+ln
        if typ == b'IHDR': w,h,bd,ct,_,_,il = struct.unpack('>IIBBBBB', body)
        elif typ == b'PLTE': plte = [tuple(body[i:i+3]) for i in range(0,len(body),3)]
        elif typ == b'tRNS': trns = body
        elif typ == b'IDAT': idat += body
        elif typ == b'IEND': break
    assert bd == 8 and il == 0, (bd, il)
    ch = {0:1,2:3,3:1,4:2,6:4}[ct]
    raw = zlib.decompress(idat); stride = w*ch; out = bytearray(); prev = bytearray(stride); i = 0
    for y in range(h):
        f = raw[i]; i += 1; line = bytearray(raw[i:i+stride]); i += stride
        for x in range(stride):
            a = line[x-ch] if x >= ch else 0; b = prev[x]; c = prev[x-ch] if x >= ch else 0
            if f == 1: line[x] = (line[x]+a) & 255
            elif f == 2: line[x] = (line[x]+b) & 255
            elif f == 3: line[x] = (line[x]+((a+b)>>1)) & 255
            elif f == 4:
                p = a+b-c; pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                line[x] = (line[x] + (a if pa<=pb and pa<=pc else (b if pb<=pc else c))) & 255
        out += line; prev = line
    px = []
    for j in range(w*h):
        if ct == 6: px.append(tuple(out[j*4:j*4+4]))
        elif ct == 2: px.append(tuple(out[j*3:j*3+3])+(255,))
        elif ct == 3:
            k = out[j]; r,g,b = plte[k]; a = trns[k] if trns and k < len(trns) else 255; px.append((r,g,b,a))
        elif ct == 0: v = out[j]; px.append((v,v,v,255))
        elif ct == 4: v = out[j*2]; px.append((v,v,v,out[j*2+1]))
    return w, h, px
def write_png(path, w, h, px):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w): raw += bytes(px[y*w+x])
    def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t+b) & 0xffffffff)
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))
