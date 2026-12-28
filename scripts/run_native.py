"""Execute one reviewed local syntax file and retain returned evidence."""
import sys
sys.dont_write_bytecode=True
import argparse
import asyncio
import json
from pathlib import Path
from audit import audit, validate
from environment import native

def decode_stata(raw):
    res=json.loads(raw)
    data=res.get('data') or {}
    if not res.get('success') or data.get('rc')!=0 or not str(data.get('stdout') or '').strip():
        raise ValueError('Stata 未产生可核验结果，检查原始返回')
    text=data['stdout']
    for source in (res,data):
        warnings=source.get('warnings') or []
        for item in warnings if isinstance(warnings,list) else [warnings]:
            label='MCP notice' if item=='Command risk categories: data-mutating.' else 'Warnings'
            text+=f'\n{label}\n{item}\n'
        if source.get('truncated'):
            text+='\nWarnings\ntruncated\n'
    return text

def split_models(code):
    import re
    parts=re.split(r'(?m)^\* @model[ \t]*\r?$',code)
    if any(not part.strip() for part in parts):
        raise ValueError('模型分段不能为空')
    return parts

async def execute(args,code,cfg,record):
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    server=StdioServerParameters(command=cfg['command'],args=cfg.get('args',[]),
                                env=cfg.get('env'),cwd=cfg.get('cwd'))
    async with stdio_client(server) as (r,w), ClientSession(r,w) as client:
        await client.initialize()
        async def call(tool,**kw):
            res=await client.call_tool(tool,kw)
            text='\n'.join(c.text for c in res.content if c.type=='text')
            if tool!='spss_connect' or res.isError:
                record['text']=text
            if res.isError or not text.strip():
                raise RuntimeError(tool+' 失败或没有输出')
            return text
        if args.engine=='stata':
            complete=[]
            for index,block in enumerate(split_models(code),1):
                record['text']=''
                try:
                    result=decode_stata(await call('stata_run',code=block))
                    record['text']=result
                    alerts=audit(result,[r'\S'])
                    if alerts:
                        raise RuntimeError('第 %d 段暂停 '%index+' / '.join(alerts))
                finally:
                    if record['text']:
                        complete.append(record['text'])
                    record['text']='\n'.join(complete)
        else:
            await call('spss_connect')
            await call('spss_execute_syntax',syntax=code)

def main(args):
    validate(args.expect)
    if args.source.suffix.lower()!=dict(stata='.do',spss='.sps')[args.engine]:
        raise ValueError('语法文件扩展名与软件不符')
    code=args.source.read_text(encoding='utf-8-sig')
    if not code.strip() or args.timeout<=0:
        raise ValueError('检查输入内容和超时时间')
    if args.log.exists() or args.log.is_symlink() or not args.log.parent.is_dir():
        raise ValueError('日志已存在或目录无效。请给出新路径，尚未执行')
    if args.engine=='stata':
        split_models(code)
    cfg=native(args.engine,args.config)
    record={'text':''}
    try:
        asyncio.run(asyncio.wait_for(execute(args,code,cfg,record),timeout=args.timeout))
    finally:
        if record['text'].strip():
            with args.log.open('x',encoding='utf8') as f:
                f.write(record['text'])
    issues=audit(record['text'],args.expect)
    if issues:
        raise SystemExit('\n'.join(issues))
    print('输出初筛通过，待核对统计结果',args.log)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('engine',choices=['spss','stata'])
    p.add_argument('source',type=Path)
    p.add_argument('log',type=Path)
    p.add_argument('--config',type=Path)
    p.add_argument('--timeout',type=float,default=720)
    p.add_argument('--expect',action='append',default=[])
    args=p.parse_args()
    try:
        main(args)
    except Exception as exc:
        while isinstance(exc,BaseExceptionGroup):
            exc=exc.exceptions[0]
        raise SystemExit(f'未通过 {type(exc).__name__} {exc}。重试前检查数据和已有输出，勿重复写入。')
