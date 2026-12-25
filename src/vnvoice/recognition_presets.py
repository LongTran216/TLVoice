"""Offline preset selection, no download or inference."""

def recognition_preset(kind, inspect_model, inspect_asr, *, current_model=None):
    if kind == 'smart':
        if current_model not in ('tiny', 'base', 'small', 'medium', 'large-v3-turbo', 'large-v3'):
            return None
        return dict(model=current_model, mode='adaptive', alignment='precise',
                    language=None, label='Thông minh', independent=False)
    if kind == 'cpu':
        order = ('medium', 'small', 'base', 'tiny', 'large-v3-turbo', 'large-v3')
        mode, alignment, language, label = 'adaptive', 'balanced', None, 'Cân bằng CPU'
    elif kind == 'precision':
        order = ('large-v3', 'large-v3-turbo', 'medium', 'small', 'base', 'tiny')
        mode, alignment, language, label = 'speech_first', 'precise', None, 'Ưu tiên chính xác'
    else:
        raise ValueError('Unknown recognition preset')
    model = next((name for name in order if inspect_model(name)['ready']), None)
    if model is None:
        return None
    return dict(model=model, mode=mode, alignment=alignment, language=language, label=label,
                independent=kind == 'precision' and bool(inspect_asr('sensevoice')['ready']))
