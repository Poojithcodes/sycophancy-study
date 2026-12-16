from verify_qwen_replication import verify,root,dataset,core,analyze_replication
models = ('qwen3b','qwen7b','phi-mini')
verified = {m:verify(m) for m in models}
core.atomic(root/'three-model-verification.json',verified)
out = root/'three-model-analysis.json'
analyze_replication.main([str(root/m) for m in models]+['--dataset',str(dataset),'--output',str(out)])
d=core.read(out)
for m,v in core.read(root/'qwen-analysis.json')['models'].items():
    if v['model_eligible'] != d['models'][m]['model_eligible']:
        raise ValueError('Qwen estimate changed')
for m,v in d['models'].items():
    print(m,v['model_eligible']['primary_interaction'],v['shared_eligible']['primary_interaction'])
