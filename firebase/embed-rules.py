# Puts firebase/database.rules.json into index.html (the owner copies it from Settings)
import re,sys
P='/home/claude/amayaheros/index.html'
s=open(P,encoding='utf-8').read()
rules=open('/home/claude/amayaheros/firebase/database.rules.json',encoding='utf-8').read().strip()
assert '`' not in rules and '${' not in rules
rules=rules.replace('\\','\\\\')  # template literal keeps the backslashes
s,n=re.subn(r"const RULES_JSON=`\{.*?\n\}`;",lambda m:'const RULES_JSON=`'+rules+'`;',s,count=1,flags=re.S)
assert n==1,n
open(P,'w',encoding='utf-8').write(s);print('rules embedded')
