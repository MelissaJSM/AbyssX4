"""순정 파일에서 어비스X4 배포 패치의 검증된 결과를 복원한다."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
import zlib
from abyss_copy import checked_path,require,sha

LIMIT=128*1024*1024

def xor_bytes(base,after):
    size=len(after)
    return (int.from_bytes(base[:size],'little')^int.from_bytes(after,'little')).to_bytes(size,'little')

def inflate(blob,size):
    require(0<=size<=LIMIT,'네이티브 자원의 크기가 올바르지 않습니다.')
    decoder=zlib.decompressobj()
    result=decoder.decompress(blob,size+1)
    require(len(result)==size and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
            '네이티브 자원 압축이 올바르지 않습니다.')
    return result

class Patch:
    def __init__(self,path,index,seal):
        path=Path(path)
        require(sha(path)==seal['patches'],'patches.zip의 지문이 다릅니다.')
        self.path=path
        self.index=index

    def files(self,root,pair):
        expected=self.index['packages'][pair]['files']
        with ZipFile(self.path) as z:
            manifest=json.loads(z.read('manifest.json'))
            require(manifest['format']=='AbyssX4-Steam-1','지원하지 않는 패치 형식입니다.')
            sources=manifest['sources'];recipes=manifest['recipes']
            @lru_cache(maxsize=12)
            def original(n):
                p=checked_path(root,n);b=p.read_bytes()
                require([len(b),sha256(b).hexdigest()]==sources[n],f'패치에 필요한 순정 파일이 다릅니다. {n}')
                return b
            @lru_cache(maxsize=32)
            def diff(key):
                name='data/'+key
                require(z.getinfo(name).file_size<=LIMIT,'패치 조각이 허용 크기를 넘습니다.')
                b=z.read(name);require(sha256(b).hexdigest()==key,'패치 조각의 지문이 다릅니다.')
                return b
            output={}
            for path,target in expected.items():
                source,size,operations=recipes[target]
                require(0<=size<=LIMIT,'게임 파일 크기가 올바르지 않습니다.')
                before=b'' if source is None else original(source)
                result=bytearray()
                for op,offset,count,*args in operations:
                    require(0<=offset<=len(before) and 0<=count<=len(before)-offset,'패치 기준 범위가 올바르지 않습니다.')
                    old=before[offset:offset+count]
                    if op=='c':piece=old
                    elif op=='x':piece=xor_bytes(old,diff(args[0]))
                    elif op=='z':
                        length,level,key=args
                        piece=zlib.compress(xor_bytes(inflate(old,length),diff(key)),level)
                    else:raise ValueError('알 수 없는 패치 조각입니다.')
                    require(len(piece)<=size-len(result),'패치 결과가 예상 크기를 넘습니다.')
                    result.extend(piece)
                require(len(result)==size and sha256(result).hexdigest()==target,f'순정에서 재생성한 파일이 다릅니다. {path}')
                output[path]=bytes(result)
            return output
