from jobs import require
import re
def candidate(ass):
 lines=ass.splitlines(keepends=True);n=0;retained=0
 for i,line in enumerate(lines):
  if not line.startswith(b'Dialogue:'):continue
  n+=1
  require(b'pos(540,1450)' in line,'layout drift')
  if b'door,' in line and b'window' in line:
   retained+=1;continue
  lines[i]=line.replace(b'pos(540,1450)',b'pos(540,1534)')
 require(n==78 and retained==5,'cue drift')
 b=b''.join(lines)
 require(b.replace(b'pos(540,1534)',b'pos(540,1450)')==ass,'unexpected differences')
 return b

def endfix(b):
 require(b.count(b',0:00:26.60,Caption,')==1,'end clock drift')
 return b.replace(b',0:00:26.60,Caption,',b',0:00:26.59,Caption,')
