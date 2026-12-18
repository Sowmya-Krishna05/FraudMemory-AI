"""Reproducible, isolated local walkthrough. Does not edit analyst records."""
import app
import tempfile
from pathlib import Path

cases = [
    [4800,'helpdesk@demo','DX-184','Courier refund',True,True],
    [3900,'parcelcare@demo','DX-184','Courier refund',True,True],
    [720,'market@demo','GM-902','Groceries',False,False]
]

def replay():
    app.LIVE=False
    app.MODE='Local'
    with tempfile.TemporaryDirectory() as folder:
        app.DB=Path(folder)/'demo.db'
        i=0
        for step,action in enumerate(['Start','02','Review','01','Review','Fraud','02','Review','03','Review','Genuine','Reload','02','Review']):
            if action.isdigit(): i=int(action)-1
            x=dict(zip(app.FIELDS,cases[i]))
            verb='review' if action=='Review' else 'retain' if action in ('Fraud','Genuine') else 'list'
            r=app.handle(dict(action=verb,case=x.copy(),label=action))
            lines=['FRAUDMEMORY AI    /    ANALYST CONSOLE                  LOCAL MEMORY',
                   'Sowmya Balagam    •    Synthetic payments                %02d / 14'%(step+1),'',
                   '> '+dict(Start='Open review desk',Reload='Reconnect to saved ledger',Review='Recall cases and score payment',Fraud='Retain confirmed fraud',Genuine='Retain verified genuine payment').get(action,'Load payment '+action),'',
                   'PAYMENT          INR {:,}      {}'.format(x['amount'],x['payee']),
                   'DEVICE           '+x['device']+'         '+x['story'],
                   'FIRST PAYMENT    '+str(x['new'])+'           URGENT   '+str(x['rush']),'']
            if verb=='review':
                lines+=['BASELINE   %d     →     WITH MEMORY   %d / 100'%(r['base'],r['score']),
                        ' + '.join(f'{v} {k}' for k,v in r['facts']) or 'No baseline flags',
                        'Linked cases     %d / %d retrieved'%(len(r['matches']),r['retrieved'])]
                for m in r['matches']: lines.append(f"{m['id']}   +{m['weight']}   same "+' and '.join(m['shared']))
                lines.append('NEXT   '+r['action'])
            elif verb=='retain': lines+=['SAVED   '+r['saved']+'   •   '+action]
            else: lines+=['Ready for review   /   No verdict inferred']
            lines+=['']*(15-len(lines))+['CASE MEMORY      {:02d} verified'.format(len(r['rows']))]
            for row in r['rows']:
                c=row['case']
                lines.append(f"{row['id']}     {c['payee']:<20} {c['device']}     {row['label']}")
            yield lines

if __name__=='__main__':
    for page in replay():
        print('\n'.join(page))
        input('Enter to continue ')
