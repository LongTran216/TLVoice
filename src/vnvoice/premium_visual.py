"""Theme-derived QSS button finishes. No per-widget effects or geometry changes."""
from .studio_palette import mix, accent_text
from .ui_contrast import contrast_ratio

FINISHES = {'matte':'Matte · Phẳng', 'gloss':'Premium Gloss · Bóng nhẹ',
            'metal':'Metallic · Ánh kim', 'glow':'Soft Glow · Viền sáng',
            'glass':'Glass · Kính mô phỏng', 'gradient':'Gradient · Chuyển sắc',
            'silk':'Silk · Lụa satin', 'aurora':'Aurora · Ánh sắc',
            'enamel':'Enamel · Men sứ', 'brushed':'Brushed · Kim loại xước',
            'prism':'Prism · Lăng kính', 'velvet':'Velvet · Nhung mờ', 'sapphire':'Sapphire · Ánh lam',
            'carbon':'Carbon · Sắc sâu', 'halo':'Halo · Viền tinh tế'}

def normalize_finish(value):
    return value if isinstance(value,str) and value in FINISHES else 'gloss'

def safe_stop(base, target, amount, ink):
    for i in range(21):
        color=mix(base,target,amount*(20-i)/20)
        if contrast_ratio(color,ink)>=4.5:return color
    return base

def stops(base, ink, finish, strength, state='normal'):
    strength=max(0,min(100,int(strength)))/100
    if finish=='matte' or not strength or state=='pressed':return [(0,base),(1,base)]
    recipes={'sapphire':[(0,'#91caff',.28),(.45,'#ffffff',.08),(1,'#263568',.32)],
             'carbon':[(0,'#ffffff',.10),(.35,'#000000',.12),(1,'#000000',.32)],
             'halo':[(0,'#ffffff',.20),(.55,'#ffffff',.04),(1,'#000000',.12)],
             'enamel':[(0,'#ffffff',.32),(.18,'#ffffff',.12),(.65,'#000000',.03),(1,'#000000',.20)],
             'brushed':[(0,'#000000',.12),(.22,'#ffffff',.20),(.48,'#000000',.06),(.73,'#ffffff',.14),(1,'#000000',.12)],
             'prism':[(0,'#f6c9a0',.24),(.48,'#ffffff',.10),(1,'#90b9ec',.28)],
             'velvet':[(0,'#000000',.22),(.50,'#ffffff',.08),(1,'#000000',.22)],
             'gradient':[(0,'#ffffff',.24),(1,'#000000',.25)],
             'silk':[(0,'#000000',.08),(.35,'#ffffff',.19),(.75,'#ffffff',.04),(1,'#000000',.10)],
             'aurora':[(0,'#88bfff',.28),(.55,'#ffffff',.06),(1,'#c69aff',.28)],
             'gloss':[(0,'#ffffff',.16),(.48,'#ffffff',.04),(1,'#000000',.12)],
             'metal':[(0,'#ffffff',.30),(.46,'#ffffff',.12),(.50,'#000000',.13),(1,'#ffffff',.07)],
             'glow':[(0,'#ffffff',.10),(1,'#000000',.08)],
             'glass':[(0,'#ffffff',.25),(.45,'#ffffff',.09),(.48,'#000000',.06),(1,'#000000',.12)]}
    return [(pos,safe_stop(base,target,amount*strength,ink)) for pos,target,amount in recipes.get(finish,recipes['gloss'])]

def button_finish_style(p, finish='gloss', strength=65, radius=7, scope='shell'):
    finish=normalize_finish(finish); radius=max(3,min(12,int(radius)))
    if scope=='recognition':
        groups=[('QPushButton[recognitionRole="primary"]',True),('QPushButton[recognitionRole="secondary"]',False)]
    else:
        groups=[('QPushButton, QDialog QPushButton, QMessageBox QPushButton, QPushButton#workflowStep',True),('QPushButton[studioRole="secondary"], QToolButton[studioRole="secondary"], QPushButton#playerToggle',False)]
    rules=[]
    for selectors,primary in groups:
        ink=accent_text(p.accent) if primary else p.text
        for state,base in [('normal',p.accent if primary else p.secondary),('hover',p.accent_hover if primary else p.hover),('pressed',p.accent_pressed if primary else p.surface)]:
            if contrast_ratio(base,ink)<4.5:base=p.accent if primary else p.secondary
            colors=stops(base,ink,finish,strength,state)
            direction='x1:0,y1:0,x2:1,y2:1,' if finish in ('gradient','aurora','prism','brushed','sapphire','carbon') else 'x1:0,y1:0,x2:0,y2:1,'
            gradient='qlineargradient('+direction+','.join(f'stop:{pos} {color}' for pos,color in colors)+')'
            sel=', '.join(s.strip()+(':enabled' if state=='normal' else ':'+state+':enabled') for s in selectors.split(','))
            border=p.focus if state=='hover' or (finish in ('glow','halo') and strength) else (p.accent if primary else p.outline)
            rules.append(f'{sel} {{ background: {gradient}; color: {ink}; border: 1px solid {border}; border-radius: {radius}px; }}')
        sel=', '.join(s.strip()+':focus:enabled' for s in selectors.split(','))
        rules.append(f'{sel} {{ border-color: {p.focus}; }}')
    return '\n'+'\n'.join(rules)


def studio_surface_style(p, finish='gloss', strength=65):
    """Static theme-aware panel accents; no costly blur or animation."""
    finish=normalize_finish(finish)
    strength=max(0,min(100,int(strength)))/100
    amount=0 if finish=='matte' else strength*.16
    end=safe_stop(p.surface,p.accent,amount,p.text)
    # Keep muted text legible on the hero as well.
    if contrast_ratio(end,p.muted)<4.5: end=p.surface
    return f"""
QFrame#audioStudioHero {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {p.surface},stop:1 {end}); border:1px solid {p.outline}; border-radius:9px; }}
QFrame#modelCenterBody {{ background:{p.surface}; border:1px solid {p.outline}; border-radius:8px; }}
QFrame#audioStudioCard {{ background:{p.surface}; border:1px solid {p.outline}; border-radius:8px; }}
QLabel#audioStudioTitle {{ font-size:15pt; font-weight:600; color:{p.text}; }}
QToolButton[audioDisclosure="true"] {{ background:{p.secondary}; color:{p.text}; border:1px solid {p.outline}; border-radius:7px; padding:8px; text-align:left; font-weight:600; }}
QToolButton[audioDisclosure="true"]:checked {{ border-color:{p.focus}; }}
QToolButton[audioDisclosure="true"]:hover {{ background:{p.hover}; }}
QToolButton[audioDisclosure="true"]:focus {{ border-color:{p.focus}; }}
"""


def workspace_finish_style(p, finish='gloss', strength=65, foreground=None):
    """Static accents on selected controls and header only; no media overlays."""
    finish=normalize_finish(finish)
    strength=max(0,min(100,int(strength)))
    if finish=='matte' or not strength: return ''
    ink=accent_text(p.accent)
    def gradient(colors):
        return 'qlineargradient(x1:0,y1:0,x2:1,y2:1,'+','.join(f'stop:{pos} {color}' for pos,color in colors)+')'
    selected=gradient(stops(p.accent,ink,finish,strength))
    title_ink=foreground or p.text
    end=safe_stop(p.surface,p.accent,strength/100*.18,title_ink)
    if min(contrast_ratio(end,p.text),contrast_ratio(end,p.muted),contrast_ratio(end,title_ink))<4.5: end=p.surface
    header=gradient([(0,p.surface),(1,end)])
    return f"""
QFrame#hero, QFrame#workflowRibbon {{ background: {header}; }}
QListWidget#studioNav::item:selected:enabled {{ background: {selected}; color: {ink}; }}
QTabBar::tab:selected:enabled {{ background: {selected}; color: {ink}; }}
QPushButton#workflowStep[activeStep="true"]:enabled {{ background: {selected}; color: {ink}; border-color: {p.focus}; }}
"""
