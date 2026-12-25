"""Validate explicitly approved acoustic proposals against current cue state."""
def approved_changes(report, output, selected, cues, locked, bindings):
    rows=report['rows']; locked=set(locked)
    if len(rows)!=len(cues): raise ValueError('Phụ đề đã thay đổi.')
    for i,(r,c) in enumerate(zip(rows,cues)):
        if (r['row'],r['text'],r['start_ms'],r['end_ms'],r['label'],r['locked'])!=(i+1,c.text,c.start_ms,c.end_ms,c.speaker,i in locked):
            raise ValueError('Dữ liệu hoặc khóa đã thay đổi.')
    proposals={}
    for r in output['results']:
        i=r['row']
        if type(i) is not int or not 1<=i<=len(rows) or i in proposals: raise ValueError('Đề xuất không hợp lệ.')
        proposals[i]=r
    changes=[]
    for i in dict.fromkeys(selected):
        r=proposals.get(i,{})
        if type(i) is not int or r.get('status')!='proposed_for_manual_approval' or i-1 in locked: raise ValueError('Không thể áp dụng đề xuất.')
        old=rows[i-1]['label']; name=r.get('identity')
        if not isinstance(name,str) or not name.strip() or r.get('previous_label')!=old: raise ValueError('Danh tính không hợp lệ.')
        if name==old: continue
        if bindings.get(old): raise ValueError('Vai hiện tại đã gán giọng TTS; hãy sửa thủ công.')
        changes.append((i-1,name))
    return changes
