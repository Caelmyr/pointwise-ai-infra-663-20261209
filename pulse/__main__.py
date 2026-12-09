import json
import sys
from .console import Console

MAX_LINE=65536


def object_pairs(items):
    result={}
    for key,value in items:
        if key in result:
            raise ValueError('duplicate member')
        result[key]=value
    return result


def bad_constant(text):
    raise ValueError(f'invalid JSON constant {text}')


def process(console,line):
    try:
        q=json.loads(line.decode(),object_pairs_hook=object_pairs,parse_constant=bad_constant)
        return console.dispatch(q)
    except (ValueError,UnicodeError,RecursionError):
        return {'error':'invalid_json','message':'expected one UTF-8 JSON request'}


def run(source,sink):
    console=Console()
    while data:=source.readline(MAX_LINE+1):
        if len(data)>MAX_LINE:
            while data and not data.endswith(b'\n'):
                data=source.readline(MAX_LINE+1)
            reply={'error':'line_too_long','message':'request exceeds 65536 bytes'}
        else:
            reply=process(console,data)
        sink.write(json.dumps(reply,separators=(',',':'))+'\n')
        sink.flush()


if __name__=='__main__':
    run(sys.stdin.buffer,sys.stdout)
