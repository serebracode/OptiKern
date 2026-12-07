"""Conservative policy for horizontal optical kerning, not universal prohibitions."""
import re
import unicodedata

SUPPORTED_SCRIPTS={None,'None','latin','cyrillic','greek','armenian','georgian','cherokee','coptic'}
DIGITS=('zero','one','two','three','four','five','six','seven','eight','nine')


def tabular_names(rows):
    groups={};result=set()
    for row in rows:
        name=row['name'];parts=name.split('.',1);suffix=parts[1] if len(parts)>1 else ''
        if set(suffix.split('.'))&{'tf','tosf','tnum','tab','tabular','monospace'}:result.add(name)
        if parts[0] in DIGITS:groups.setdefault(suffix,{})[parts[0]]=row
    for group in groups.values():
        if len(group)==10:
            widths=[r.get('width') for r in group.values()]
            if all(w is not None and w>0 for w in widths) and max(widths)-min(widths)<=1e-6:
                result.update(r['name'] for r in group.values())
    return result


def exclusion_reason(row,tabular=()):
    name=row['name'];char=row.get('char');category=row.get('category');sub=row.get('subcategory','')
    if not row['export']:return 'Non-exporting glyph'
    if name in ('.notdef','.null','nonmarkingreturn','CR'):return 'Missing-glyph or control placeholder'
    if category=='Separator' or char and (char.isspace() or unicodedata.category(char)[0] in ('C','Z')):
        return 'Whitespace/control: preserve advance; no outline-pair model'
    combining=(char and unicodedata.category(char).startswith('M')) or (category=='Mark' and sub!='Spacing')
    if combining or row.get('mark_anchors'):return 'Combining mark: anchor positioning, not optical pair kerning'
    if row.get('width',1)<=0:return 'Nonpositive advance: separate positioning policy required'
    if name in tabular:return 'Tabular figures: preserve equal-width layout'
    # Glyphs: 0=LTR, 1=neutral (punctuation), 2=RTL, 3/4=vertical.
    if row.get('direction',0) not in (0,1,None):return 'Writing direction not supported by this LTR model'
    if category=='Letter' and row.get('script') not in SUPPORTED_SCRIPTS:return 'Contextual/script shaping not supported by this model'
    if char and unicodedata.east_asian_width(char) in ('F','W') and row.get('width')==row.get('upm'):
        return 'Full-width glyph: preserve intentional fixed advance'
    if (re.search(r'\.(?:numr|dnom|sups|subs)(?:\.|$)',name)
            or re.search(r'(?:superior|inferior)(?:\.|$)',name)
            or char and any(word in unicodedata.name(char,'') for word in ('SUPERSCRIPT','SUBSCRIPT'))):
        return 'Fraction/superior/inferior layout: preserve specialized spacing'
    return None


def inventory_policy(rows):
    tabular=tabular_names(rows);included=[];excluded=[]
    for row in rows:
        reason=exclusion_reason(row,tabular)
        if reason:excluded.append({'names':[row['name']],'reason':reason})
        else:included.append(row['name'])
    return sorted(included),excluded
