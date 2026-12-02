"""Plot only the saved, provenance-bound descriptive CPU extension tables."""
import csv
import hashlib
import html
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/analysis/extensions_v1'
PUBLIC=ROOT/'reports/stage1/v39'


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    a=json.loads((SOURCE/'analysis.json').read_text(encoding='utf-8'))
    figures=SOURCE/'figures';figures.mkdir(exist_ok=True)
    def save(fig,name):
        fig.tight_layout()
        for suffix in ['png','svg','pdf']:fig.savefig(figures/(name+'.'+suffix),dpi=180,bbox_inches='tight')
        plt.close(fig)
    fig,axes=plt.subplots(2,1,figsize=(4.5,5.5))
    for axis,metric,label in [(axes[0],'accuracy','Accuracy (%)'),(axes[1],'FNR','False-negative rate (%)')]:
        for j,lang in enumerate(['en','vi']):
            rr=[next(r for r in a['qwen_person_sensitivity'] if r['condition']=='B' and r['scope']==scope and r['language']==lang) for scope in ['full600','excluding_person496']]
            axis.bar([i+(j-.5)*.32 for i in range(2)],[100*r[metric] for r in rr],width=.32,label=lang.upper(),color=['#246b96','#c46826'][j])
        axis.set_xticks([0,1],['Full RePOPE\nn=600, positive=294','Exclude person\nn=496, positive=210']);axis.set_ylabel(label);axis.set_ylim(0,100 if metric=='accuracy' else 40)
    axes[0].legend(frameon=False);fig.suptitle('Qwen B: object/prompt sensitivity',fontsize=11)
    save(fig,'qwen_person_sensitivity')
    fig,axis=plt.subplots(figsize=(7,3.2))
    labels=[]
    for j,lang in enumerate(['en','vi']):
        rr=[next(r for r in a['binary'] if r['model']==model and r['condition']=='B' and r['dataset']==ds and r['language']==lang) for model,ds in [('qwen','repope'),('gemma','repope'),('qwen','vsr'),('gemma','vsr')]]
        axis.bar([i+(j-.5)*.32 for i in range(4)],[r['J'] for r in rr],width=.32,label=lang.upper(),color=['#246b96','#c46826'][j])
    axis.set_xticks(range(4),['Qwen\nRePOPE','Gemma\nRePOPE','Qwen\nVSR','Gemma\nVSR']);axis.set_ylabel("Youden's J");axis.set_ylim(0,1);axis.legend(frameon=False)
    axis.set_title('Condition B binary discrimination at the observed operating point')
    save(fig,'binary_J')
    fig,axis=plt.subplots(figsize=(7,3.2))
    for j,lang in enumerate(['en','vi']):
        rr=[next(r for r in a['tally117_complexity'] if r['model']==model and r['condition']=='B' and r['category']==cat and r['language']==lang) for model,cat in [('qwen','simple'),('qwen','complex'),('gemma','simple'),('gemma','complex')]]
        axis.bar([i+(j-.5)*.32 for i in range(4)],[100*r['exact_match'] for r in rr],width=.32,label=lang.upper(),color=['#246b96','#c46826'][j])
    axis.set_xticks(range(4),['Qwen simple\nn=59','Qwen complex\nn=58','Gemma simple\nn=59','Gemma complex\nn=58']);axis.set_ylabel('All-expected exact match (%)');axis.set_ylim(0,100);axis.legend(frameon=False)
    axis.set_title('Condition B counting: 117 unrewritten questions, all responses valid')
    save(fig,'tally117_complexity')
    PUBLIC.mkdir(parents=True,exist_ok=True)
    (PUBLIC/'tables').mkdir(exist_ok=True);(PUBLIC/'figures').mkdir(exist_ok=True)
    aggregates=['constants','binary','repope_subgroups','repope_paired','qwen_person_sensitivity','tally117_complexity','tally_coverage']
    for name in aggregates:shutil.copyfile(SOURCE/(name+'.csv'),PUBLIC/'tables'/(name+'.csv'))
    for path in figures.iterdir():shutil.copyfile(path,PUBLIC/'figures'/path.name)
    intro='<meta charset="utf-8"><title>EN–VI descriptive analyses</title><style>body{font:18px Georgia;max-width:1100px;margin:35px auto}img{max-width:100%}a{color:#164a73}</style><h1>Saved-output descriptive analyses</h1><p>Frozen Condition A and post-hoc Condition B. No new GPU inference or confidence intervals. Source: final adjudicated manifest and 8,000 saved experimental cells.</p>'
    content=intro+'<ul>'+''.join('<li><a href="tables/'+name+'.csv">'+html.escape(name)+'</a></li>' for name in aggregates)+'</ul>'
    content+=''.join('<figure><img src="figures/'+name+'.png"><figcaption>'+caption+'</figcaption></figure>' for name,caption in [('qwen_person_sensitivity','Removing all person questions changes the selected frame and denominators; this is descriptive sensitivity, not a prompt intervention.'),('binary_J','J and balanced accuracy describe the same discrimination contrast; neither identifies a vision-encoder mechanism.'),('tally117_complexity','Three rewritten questions excluded; five source-label corrections retained. Source complexity checked for the retained 117 questions.')])
    (PUBLIC/'index.html').write_text(content,encoding='utf-8')
    # Internal demo adds navigation to saved real cases and exact translation inventory.
    internal=content.replace('tables/','').replace('src="figures/','src="figures/')
    internal+='<h2>Offline demonstration</h2><p><a href="../../report_assets/v2/index.html">Open 21 saved cases / 168 genuine predictions</a>. Case notes are interpretations, not new human-adjudicated visual causes.</p><p><a href="translation_review.html">Bounded translation review: nine prompt pairs</a></p>'
    (SOURCE/'index.html').write_text(internal,encoding='utf-8')
    paths=list((PUBLIC/'tables').glob('*.csv'))+list((PUBLIC/'figures').glob('*'))
    (PUBLIC/'figure_provenance.json').write_text(json.dumps({'source':str(SOURCE.relative_to(ROOT)),'new_model_calls':0,'new_bootstrap_runs':0,'files':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'figures':3,'aggregate_tables':len(aggregates),'public_index':str(PUBLIC/'index.html'),'private_demo':str(SOURCE/'index.html')}))


if __name__=='__main__':main()
