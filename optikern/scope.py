"""Scope selection, representative classes and transactional LTR class output."""
import copy
import hashlib
import re
import math

PREFIX='OK_'
def select_names(inventory):
    from optikern.eligibility import inventory_policy
    names,_=inventory_policy(inventory)
    if not names:raise ValueError('No eligible glyphs in this scope')
    return sorted(names)


def class_plan(glyphs,prefix=PREFIX):
    """Approximate geometry candidates, partitioned by original memberships.

    Field values are representative estimates, not exact solver equivalences.
    Full outlines remain available for conservative group-wide clearance guards.
    """
    import numpy as np
    from scipy.ndimage import label
    from optikern.side_classes import Silhouette,build_side_groups,side_descriptor
    top=max(g['top'] for g in glyphs.values());bottom=min(g['top']-len(g['mask']) for g in glyphs.values())
    silhouettes={};full={}
    for name,g in glyphs.items():
        a=np.asarray(g['mask'],bool);registered=np.zeros((top-bottom,a.shape[1]),bool)
        registered[top-g['top']:top-g['top']+len(a)]=a
        full[name]=Silhouette(registered,g['x'],g['advance'])
        candidate=registered
        if g['category']=='Letter':
            labels,count=label(candidate)
            if count>1:
                areas=np.bincount(labels.ravel());areas[0]=0;main=int(areas.argmax())
                if areas[main]>=.7*candidate.sum():candidate=labels==main
        silhouettes[name]=Silhouette(candidate,g['x'],g['advance'])
    result={'left':{},'right':{},'glyphs':sorted(glyphs),'policy':'geometry_representatives_with_full_outline_clearance_guard'}
    for side in ('left','right'):
        buckets={}
        for name,g in glyphs.items():
            seed=('existing:'+g[side+'_group'] if g.get(side+'_group') else
                  'inherited:'+g[side+'_inherit'] if g.get(side+'_inherit') else '')
            buckets.setdefault(seed,{})[name]=silhouettes[name]
        for seed,bucket in buckets.items():
            candidate=({'seed':list(bucket)} if seed else build_side_groups({'master':bucket},tolerance=1,depth=8)[side])
            for members in candidate.values():
                members=sorted(members)
                # Choose a central observed side, not a name-length accident.
                # Linear work in group size; no all-pairs optical matrix.
                profiles={n:side_descriptor(silhouettes[n],side,8) for n in members}
                position=np.stack([profiles[n][1] for n in members])
                occupancy=np.stack([profiles[n][2] for n in members])
                presence=np.stack([profiles[n][0] for n in members])
                median_position=np.median(position,axis=0)
                median_occupancy=np.mean(occupancy,axis=0)>=.5
                median_presence=np.mean(presence,axis=0)>=.5
                representative=min(members,key=lambda n:(
                    np.max(np.abs(profiles[n][1]-median_position)),
                    np.count_nonzero(profiles[n][0]!=median_presence),
                    np.count_nonzero(profiles[n][2]!=median_occupancy),n))
                suffix=hashlib.sha256((side+'\0'+'\0'.join(members)).encode()).hexdigest()[:10]
                readable=re.sub('[^A-Za-z0-9_]','_',representative)[:24]
                group=prefix+('L_' if side=='left' else 'R_')+readable+'_'+suffix
                result[side][group]={'members':members,'representative':representative}
    # Worst envelopes are conservative for every cross-product member pair.
    for side in ('left','right'):
        for group in result[side].values():
            edges=[]
            for name in group['members']:
                g=full[name];a=g.mask;present=a.any(axis=1)
                edge=(np.argmax(a,axis=1)+g.origin_x if side=='left' else
                      a.shape[1]-1-np.argmax(a[:,::-1],axis=1)+g.origin_x-g.advance)
                edges.append(np.where(present,edge,np.inf if side=='left' else -np.inf))
            group['envelope']=(np.min(edges,axis=0) if side=='left' else np.max(edges,axis=0)).tolist()
    result['pairs']=len(result['left'])*len(result['right'])
    return result


def group_safe_shift(right,left):
    import numpy as np
    r=np.asarray(right['envelope']);l=np.asarray(left['envelope'])
    r=np.maximum.reduce([r,np.r_[-np.inf,r[:-1]],np.r_[r[1:],-np.inf]])
    valid=np.isfinite(r)&np.isfinite(l)
    return float(2-np.min(l[valid]-r[valid])) if valid.any() else -1e9


def glyph_envelopes(glyphs):
    import numpy as np
    top=max(g['top'] for g in glyphs.values());bottom=min(g['top']-len(g['mask']) for g in glyphs.values())
    result={}
    for name,g in glyphs.items():
        a=np.asarray(g['mask'],bool);present=a.any(axis=1);start=top-g['top']
        left=np.full(top-bottom,np.inf);right=np.full(top-bottom,-np.inf)
        left[start:start+len(a)]=np.where(present,np.argmax(a,axis=1)+g['x'],np.inf)
        right[start:start+len(a)]=np.where(present,a.shape[1]-1-np.argmax(a[:,::-1],axis=1)+g['x']-g['advance'],-np.inf)
        result[name]={'left':{'envelope':left},'right':{'envelope':right}}
    return result


def kerning_copy(font):
    return {str(m):{str(a):{str(b):float(v) for b,v in bs.items()} for a,bs in rows.items()} for m,rows in font.kerning.items()}


def preview_report(report):
    """Use glyph exceptions for a text trial, without creating any classes."""
    if 'classes' in report:return report
    names=sorted({n for row in report['pairs'] for n in row['names']})
    return {**report,'whole_font':True,'test_only':True,
            'classes':{'glyphs':names,'left':{},'right':{}},
            'pairs':[{**row,'class_keys':row['names'],'exception':True} for row in report['pairs']]}


class ScopedOutput:
    """Split/clone inherited groups, replace scope×scope, preserve other cells."""
    def __init__(self,font,master_id,report):
        self.font=font;self.master_id=master_id;self.report=report;self.plan=report['classes']
        self.names=set(self.plan['glyphs'])
        self.before=kerning_copy(font)
        self.groups={g.name:(g.leftKerningGroup,g.rightKerningGroup) for g in font.glyphs}
        self.assignments={}
        self.aliases={}
        whole=report.get('whole_font',False)
        rtl=getattr(font,'kerningRTL',None) or {}
        if whole and any(bs for rows in rtl.values() for bs in rows.values()):
            raise ValueError('This LTR class writer does not replace fonts with existing RTL kerning')
        active=set()
        for row in report['pairs']:
            if row.get('exception') or row.get('force_zero') or row.get('error') or row.get('boundary') or not row.get('scaled_raster_check'):continue
            if float(row['value']):active.update(row['class_keys'])
        if whole:
            other_keys=set()
            for master,rows in self.before.items():
                if master==master_id:continue
                for a,bs in rows.items():other_keys.add(a);other_keys.update(bs)
            for name,(left,right) in self.groups.items():
                self.assignments[name]=[left if left and '@MMK_R_'+left in other_keys else None,
                                        right if right and '@MMK_L_'+right in other_keys else None]
        existing={'left':{},'right':{}}
        for g in font.glyphs:
            for side,index in (('left',0),('right',1)):
                group=self.groups[g.name][index]
                if group:existing[side].setdefault(group,set()).add(g.name)
        for side,index,tag in (('left',0,'@MMK_R_'),('right',1,'@MMK_L_')):
            for group,data in self.plan[side].items():
                if whole and tag+group not in active:continue
                members=set(data['members'])
                if group in existing[side] and existing[side][group]-members:
                    raise ValueError('Class name conflicts with glyphs outside this scope')
                for name in members:
                    if font.glyphs[name] is None:raise ValueError('Missing scope glyph: '+name)
                    self.assignments.setdefault(name,list(self.groups[name]))[index]=group
                    old=self.groups[name][index]
                    if old:self.aliases.setdefault(tag+old,set()).add(tag+group)
        self.after=copy.deepcopy(self.before)
        for master,rows in self.before.items():
            target=self.after[master]
            for a,bs in rows.items():
                for b,value in bs.items():
                    for aa in {a}|self.aliases.get(a,set()):
                        for bb in {b}|self.aliases.get(b,set()):target.setdefault(aa,{})[bb]=value
        # All new classes contain selected glyphs only. Remove their inherited
        # scope cells and all selected glyph exceptions before writing new values.
        ids={str(font.glyphs[n].id) for n in self.names}|self.names
        left=ids|{'@MMK_L_'+g for g in self.plan['right']}
        right=ids|{'@MMK_R_'+g for g in self.plan['left']}
        if report.get('whole_font'):self.after[master_id]={}
        rows=self.after.setdefault(master_id,{})
        for a in list(rows):
            if a in left:
                rows[a]={b:v for b,v in rows[a].items() if b not in right}
                if not rows[a]:del rows[a]
        self.applied=0
        for row in report['pairs']:
            force_zero=row.get('force_zero',False)
            if not force_zero and (row.get('error') or not row.get('scaled_raster_check') or row.get('boundary')):continue
            a,b=row['class_keys'];value=float(row['value'])
            if row.get('exception'):
                a=str(font.glyphs[a].id);b=str(font.glyphs[b].id)
            if force_zero:value=0
            if not math.isfinite(value):raise ValueError('Invalid class value')
            if value or row.get('exception'):rows.setdefault(a,{})[b]=value
            self.applied+=1
        if whole:
            final={name:self.assignments.get(name,list(groups)) for name,groups in self.groups.items()}
            live={'@MMK_R_'+v[0] for v in final.values() if v[0]}|{'@MMK_L_'+v[1] for v in final.values() if v[1]}
            for master,table in self.after.items():
                for a in list(table):
                    if a.startswith('@MMK_') and a not in live:del table[a];continue
                    table[a]={b:v for b,v in table[a].items() if not b.startswith('@MMK_') or b in live}
                    if not table[a]:del table[a]
            # Zero exceptions are necessary only when they cancel an inherited value.
            by_id={str(g.id):g.name for g in font.glyphs}
            current=self.after[master_id]
            for a in list(current):
                for b,value in list(current[a].items()):
                    if value or a not in by_id or b not in by_id:continue
                    ga,gb=final[by_id[a]],final[by_id[b]]
                    ka='@MMK_L_'+ga[1] if ga[1] else None
                    kb='@MMK_R_'+gb[0] if gb[0] else None
                    inherited=(current.get(a,{}).get(kb,0) or current.get(ka,{}).get(b,0) or current.get(ka,{}).get(kb,0))
                    if not inherited:del current[a][b]
                if not current[a]:del current[a]
        self.used_classes={key for table in self.after.values() for a,bs in table.items() for key in (a,*bs) if key.startswith('@MMK_')}

    def apply(self):
        disable=getattr(self.font,'disableUpdateInterface',None)
        enable=getattr(self.font,'enableUpdateInterface',None)
        if disable:disable()
        try:
            for name,(left,right) in self.assignments.items():
                g=self.font.glyphs[name];g.leftKerningGroup=left;g.rightKerningGroup=right
            self.font.kerning=copy.deepcopy(self.after)
        except Exception:
            self.restore();raise
        finally:
            if enable:enable()

    def restore(self):
        for name in self.assignments:
            left,right=self.groups[name]
            g=self.font.glyphs[name];g.leftKerningGroup=left;g.rightKerningGroup=right
        self.font.kerning=copy.deepcopy(self.before)
