import json,sys
w=json.load(open(sys.argv[1])); d=json.loads(w[0]['text'])
json.dump(d['items'],open(sys.argv[2],'w')); print(len(d['items']), d.get('offset'), d.get('totalItemCount'))
