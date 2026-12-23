import json,sys
w=sys.argv[1]; V=dict(full=dict(y=.93,d=6,el=.06,fov=20),head=dict(bone='Head',dy=.10,dz=.04,d=2.2,el=.03,fov=10.5),up=dict(y=1.25,d=3.2,el=.05,fov=20),legs=dict(y=.5,d=4,el=.05,fov=17))
G=lambda n,cells,c,W,H: json.dump(dict(cols=c,w=W,h=H,views=V,cells=cells),open(f'../work/grid_{n}.json','w'))
h,m,l=w+'-hi',w+'-mid',w+'-lo'
G('a',[[h,'Idle',0,25,'full'],[h,'Idle',0,90,'full'],[h,'Idle',0,180,'full'],[m,'Idle',0,25,'full'],[l,'Idle',0,25,'full'],[h,'Idle',0,0,'head'],[h,'Idle',0,40,'head'],[h,'Idle',0,90,'head'],[h,'Idle',0,155,'head'],[m,'Idle',0,40,'head']],5,360,620)
P=[('Walk',0),('Walk',.14),('Walk',.3),('Run',.05),('Run',.3),('Drive',0),('Push',.48),('Carry',0)]
G('b',[[h,c,t,a,'full'] for a in (35,100,200) for c,t in P],8,250,460)
G('c',[[h,'Walk',i/8,90,'full'] for i in range(8)]+[[h,'Run',i/8,90,'full'] for i in range(8)],8,250,420)
V.update(eye=dict(bone='Head',dy=.095,dz=.09,d=1,el=.0,fov=7),pit=dict(bone='LeftArm',dy=-.06,d=2,el=.05,fov=14),sit=dict(bone='Hips',d=3,el=.1,fov=17),hand=dict(bone='LeftHand',d=1.6,el=.05,fov=11),rhand=dict(bone='RightHand',d=1.6,el=.05,fov=11),collar=dict(bone='Neck',d=2,el=.35,fov=14))
G('d',[[h,'Idle',0,10,'eye'],[h,'Idle',0,45,'eye'],[h,'Idle',0,90,'pit'],[h,'Walk',0,90,'pit'],[h,'Run',.05,60,'pit'],[h,'Idle',0,40,'collar'],[h,'Drive',0,40,'sit'],[h,'Drive',0,110,'sit'],[h,'Drive',0,170,'sit'],[h,'Run',.05,90,'hand'],[h,'Run',.05,-60,'rhand'],[h,'Idle',0,90,'hand'],[h,'Push',.48,-60,'rhand'],[h,'Carry',0,60,'hand'],[h,'Drive',0,100,'hand']],5,380,380)

P=[('Idle',0),('Walk',0),('Walk',.3),('Run',.1),('Run',.45),('Carry',0),('Forklift' if w == 'driver' else 'Reach',0),('Push',.48),('Drive',0)]
G('e',[[h,c,t,a,'full'] for a in (30,115,205) for c,t in P],9,220,430)
