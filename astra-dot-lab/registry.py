"""Proposal only. Import verified read-only snapshots from each authority. No write to an external registry."""
from jobs import require
import sqlite3,re,unicodedata
SOURCES={'dot','muse','scheduled','published','active'}
def concept(value):
 require(isinstance(value,str),'missing term')
 v=' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',value).casefold().replace('_',' ')))
 require(bool(v),'empty term')
 return v
def fingerprint(item,aliases):
 keys=[]
 for k in ['object','mechanism','benefit']:
  value=concept(item[k]);target=aliases.get(k,{}).get(value)
  require(bool(target),'unmapped term')
  keys.append(concept(target))
 return tuple(keys)
def decide(item,snapshots,aliases,now,max_age):
 try:
  require(set(snapshots)==SOURCES and max_age>0,'sources')
  query=fingerprint(item,aliases);decision='REVIEW'
  for source in sorted(SOURCES):
   doc=snapshots[source]
   require(doc['source']==source and doc['verified'] is True and 0<=now-doc['time']<=max_age and isinstance(doc['rows'],list),'stale')
   for other in doc['rows']:
    f=fingerprint(other,aliases)
    if f==query:
     if source in {'dot','muse'} and other['status']=='rejected' and item.get('parent')==other.get('sha') and other.get('sha') and other['id']==item['id']:
      decision='REVISION_REVIEW'
     else:return 'DUPLICATE'
    elif sum(a==b for a,b in zip(f,query))>=2:return 'HOLD_NEAR_DUPLICATE'
  return decision
 except (ValueError,KeyError,TypeError):return 'HOLD'
