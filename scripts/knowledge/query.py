"""Shell adapter to the SAME versioned core as MCP; no model process required."""
import argparse
import json

from jsonschema import ValidationError
from vrecon.knowledge_mcp import Knowledge


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',default='5.2.0',help='Observed Blender version, not an assumed compatibility claim')
    parser.add_argument('--engine',choices=['CYCLES','EEVEE','UNKNOWN'],default='CYCLES')
    sub=parser.add_subparsers(dest='operation',required=True)
    search=sub.add_parser('search')
    search.add_argument('query')
    search.add_argument('--include-recipe',action='store_true')
    search.add_argument('--include-workflow',action='store_true')
    search.add_argument('--limit',type=int,default=5)
    get=sub.add_parser('get');get.add_argument('ids',nargs='+');get.add_argument('--audit',action='store_true')
    evidence=sub.add_parser('evidence');evidence.add_argument('reference')
    args=parser.parse_args();scope=dict(blender_version=args.version,engine=args.engine)
    if args.operation=='search':
        name='blender_knowledge_search'
        arguments=dict(query=args.query,scope=scope,limit=args.limit,include_recipe=args.include_recipe,
                       include_workflow=args.include_workflow)
    elif args.operation=='get':name='blender_knowledge_get';arguments=dict(ids=args.ids,scope=scope,detail='audit' if args.audit else 'application')
    else:name='blender_knowledge_evidence';arguments=dict(reference=args.reference)
    try:result=Knowledge().call(name,arguments)
    except (ValueError,ValidationError) as exc:parser.exit(2,str(exc)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
