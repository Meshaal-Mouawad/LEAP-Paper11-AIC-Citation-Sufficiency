"""Transcribe connector-observed metadata projections; raw source locators are retained."""
import csv,json,re
from pathlib import Path
P=Path(__file__).resolve().parent
repos={'C':'greenelab/ccc-manuscript','P':'greenelab/phenoplier_manuscript','M':'greenelab/manubot-gpt-manuscript'}
models={'D':'text-davinci-003','E':'text-davinci-edit-001','U':'text-curie-001'}
# family,PR,model,API base SHA,API head SHA,state,merged,commits,changed files,adds,deletes,review states
raw='''C 18 D f66af259ed7c719a2dc50a378f354cd17507cbf0 ffabe567a642e2bd27ad0a44f7c5cad105f4fdc0 closed 0 1 11 208 183 -
C 19 D baabd493a6a1f28e2c82c1cd49f37bca8305e1b1 bc23061b0315ca23aa4504b2bb8d404b0733f248 closed 0 1 11 218 225 -
C 21 D baabd493a6a1f28e2c82c1cd49f37bca8305e1b1 3d498e79d6d0eb9259f22e51524cc4aaed69fa14 closed 0 1 11 188 216 -
C 22 D baabd493a6a1f28e2c82c1cd49f37bca8305e1b1 48c0c82f1d0ff8953fd2824b9c0081358dd542bc closed 0 1 11 212 233 -
C 23 D baabd493a6a1f28e2c82c1cd49f37bca8305e1b1 bf9b1114e9b2af2abf221fd35c4fea11fdec8747 closed 0 1 11 207 228 -
C 24 U b68944eb17cb06175e91fac7de865b765964fabf 83c8d54369c7125cc2d74eddd8bfb24411f51350 closed 0 1 10 59 44 -
C 25 D db526bce1bb9d1c2653924e6741700999bc82a87 8cbc0a904800288184f88917b736b2e8f76827fd closed 0 1 11 190 214 -
C 26 U db526bce1bb9d1c2653924e6741700999bc82a87 fe10cc13a7ef4a1e93d102ac9346bbeb0d31b6f3 closed 0 1 11 56 42 -
C 27 D db526bce1bb9d1c2653924e6741700999bc82a87 570e792eabff02b6b4bfcec0c78108f00b104352 closed 0 1 11 206 198 -
C 28 D 32d4b887bdbe6ccf9c99672071c98876abd225b2 5d0e0cb0ca8b4d7a153c8b9ef476170cf99fea12 open 0 1 11 189 200 -
C 29 U 32d4b887bdbe6ccf9c99672071c98876abd225b2 20d2c8308923845966b7c73c5b7e9246c1dba8a0 open 0 1 11 113 53 -
C 30 E 32d4b887bdbe6ccf9c99672071c98876abd225b2 563da059f67d331f22d17a298635080832082543 open 0 1 10 105 37 CC
P 58 D 3ddb94b3194b45384ca494af5fd15e46b5e22680 b552e4adef6f181f4991d7b839e117145ec733f8 closed 0 1 7 426 377 -
P 59 D 1aef3e5624ae63c20d43d617126e52dce0ae4e00 9d6f1fc816bc8eb68aaa23f1eb8ca0cbcbf16791 closed 0 1 6 367 384 -
P 60 D efb9bdd559f0ed162975076087c4be08a14375fc e6f20c9b625d1f8c992aac2bbceb667313bef76d closed 0 1 6 364 387 -
P 61 D 5cbf79d690d795b5a4deb8cbfbf8305c332a29cb 9b75f403813b774411e0b0f2b1230b883419b8b1 closed 0 1 9 430 467 -
P 62 D e37277b585e05f4f1c06519c374488c6311d1ae5 9632ee7157847e0fcf3b7719e270d8a39f5e386a closed 0 1 9 460 481 -
P 63 U eed7db29ebbfa7399d3621de91cc467fee530f4a cc5959220f2e9e95d8d4ae7aa042812a1004cae0 closed 0 1 6 273 151 -
P 64 U 45cdd6285033bcc1f7435121ac2feb7da5b890f0 6764a15a3a3aa32e0f6b2e6e8bcd95846be4f2af closed 0 1 9 274 186 -
P 65 D 45cdd6285033bcc1f7435121ac2feb7da5b890f0 018c246a6000396a510ba2de5859a8f44396cce1 closed 0 1 9 377 500 -
P 66 U 45cdd6285033bcc1f7435121ac2feb7da5b890f0 564f5cf03f7d46d99a5dbb1829db6d4bbb865f5b closed 0 1 9 268 176 -
P 67 D 982446680a909c3d489143822dc75793cc6b1c31 6c22619e70fcb5fe8be938d9006203fa8ccaeab3 open 0 1 9 384 484 -
P 68 U 982446680a909c3d489143822dc75793cc6b1c31 888b00101835a08c61df212d842a3c115a7ba08c open 0 1 9 365 195 -
P 69 E 982446680a909c3d489143822dc75793cc6b1c31 ce902fbcbb83245f19cb7f0b497fe72c9cadf150 open 0 1 8 793 173 -
M 3 D 7187c7e62e90ce2b50e57bf7ecdf75532d993c99 68267314ebd550e2e4b5f38f5354f981aabfc5dc closed 0 1 4 65 60 -
M 8 D 2af131254214755e2e79a8a48a33087a712784c6 875cb5fcc5a5389faacae01bf6f3279f52f8bb3b closed 0 1 5 63 48 -
M 9 D 3c1de5c83ed2d82827d74535e170512130b4ac52 fc1d28cef7f6b6b568e726983f5baa4ae1ff0fce closed 0 1 4 78 62 -
M 10 D 2af131254214755e2e79a8a48a33087a712784c6 f1c85c8fe9a9d1bead06e597d47fe44dfdc07d87 closed 0 1 5 62 61 -
M 30 D 74c419a464a2b0f3fd7aacc537db68ec8b112535 07666d094e7a26123b6afca13986360acfafa760 closed 1 12 5 157 169 CCCCCCCCAA'''
rows=[]
for ln in raw.splitlines():
 f,n,m,base,head,state,merged,commits,files,adds,dels,rev=ln.split();repo=repos[f];model=models[m]
 rows.append(dict(family=f,repo=repo,pr=int(n),model=model,title=f'GPT ({model}) used to revise manuscript',base_sha=base,head_sha=head,state=state,merged=int(merged),commits=int(commits),changed_files=int(files),additions=int(adds),deletions=int(dels),review_count=0 if rev=='-' else len(rev),review_states='' if rev=='-' else '|'.join('COMMENTED' if r=='C' else 'APPROVED' for r in rev),review_commit_binding='not returned' if rev!='-' else 'no formal reviews returned',url=f'https://github.com/{repo}/pull/{n}',partition='held_out' if f=='M' else 'development'))
assert len(rows)==29 and len({(r['repo'],r['pr']) for r in rows})==29
# All patch lengths from the retrieved file arrays. UTF-16 code units, not file bytes.
# All filenames returned per PR were non-null manuscript .md patches.
paths={
'C':['01.abstract','02.introduction','04.05.results_intro','04.10.results_comp','04.12.results_giant','06.discussion','08.01.methods.ccc','08.05.methods.data','08.15.methods.giant','08.20.methods.mic','20.00.supplementary_material'],
'P':['01.abstract','02.introduction','04.00.results','04.05.00.results_framework','04.05.01.crispr','04.15.drug_disease_prediction','04.20.00.traits_clustering','05.discussion','07.00.methods','50.00.supplementary_material'],
'M':['01.abstract','02.introduction','03.methods','04.results','05.conclusions']}
raw_patches='''C 18 595 9919 7301 10210 9972 10951 7984 1122 4716 1249 7126
C 19 2307 10598 8537 9886 9764 14310 8665 1130 4215 1309 6993
C 21 2236 9241 7314 9724 6601 13820 8541 1207 4689 1462 5797
C 22 2354 10523 8144 9775 9288 14530 8847 1209 4013 1339 6166
C 23 2229 9856 8250 10064 8930 13768 9192 1113 4732 1145 5994
C 24 1680 5100 2687 4306 988 2857 2995 776 3667 - 3139
C 25 2494 10243 8595 9790 9102 13622 6536 1189 4467 970 6451
C 26 1712 6191 2501 2506 5059 5423 1292 1089 4148 1255 2177
C 27 2340 10453 8436 8566 8727 14228 7144 1065 4730 1253 6054
C 28 2354 10075 7930 9005 8886 14234 5574 986 4218 1182 6145
C 29 2101 6364 5218 2391 5097 7857 3738 1269 5926 992 1426
C 30 1106 5316 5106 4555 4917 4590 1409 768 3492 - 1315
P 58 2212 8896 958 11035 - - - 17696 57358 37130
P 59 2624 8038 - 11235 - - - 18699 64548 11822
P 60 2361 7811 - 10821 - - - 17987 64419 11551
P 61 2431 7947 - 10570 5529 13313 15834 18161 61374 11373
P 62 2354 8425 - 11484 5858 14048 16745 18775 62666 11537
P 63 2298 4445 - 9319 - - - 6340 50206 6861
P 64 2304 4445 - 10300 4997 5405 5099 4568 52390 8646
P 65 1947 8792 - 10490 5688 13630 15793 18103 60972 12427
P 66 2137 4371 - 8537 5814 6550 8682 4915 49284 8457
P 67 2309 8785 - 9426 6003 14364 16352 18577 59726 12277
P 68 2264 7587 - 9607 5138 11090 11040 8762 51850 7336
P 69 - 6641 - 17804 4665 6944 10061 5856 65362 8860
M 3 1377 4430 2907 4991 -
M 8 1409 3469 2843 4201 946
M 9 1341 4352 3343 5178 -
M 10 1272 4549 2896 4625 1069
M 30 1857 5852 15991 26908 8415'''
by={(r['family'],r['pr']):r for r in rows};patches=[]
for ln in raw_patches.splitlines():
 f,n,*lens=ln.split();r=by[f,int(n)];assert len(lens)==len(paths[f]);assert sum(x!='-' for x in lens)==r['changed_files']
 for path,v in zip(paths[f],lens):
  if v!='-':patches.append({k:r[k] for k in ('family','repo','pr','model','base_sha','head_sha','partition','url')}|{'path':'content/'+path+'.md','patch_utf16_units':int(v)})
assert len(patches)==sum(r['changed_files'] for r in rows)
for name,records in [('pr_records.csv',rows),('patch_records.csv',patches)]:
 with (P/name).open('w',newline='') as out:
  w=csv.DictWriter(out,fieldnames=records[0].keys());w.writeheader();w.writerows(records)
print('PR records',len(rows),'file patches',len(patches))
