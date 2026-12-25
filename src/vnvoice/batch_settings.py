"""Compact configuration dialog, only opened from the existing task center."""
def validate_options(options):
    if type(options.get('remove_motion_aware', True)) is not bool:
        raise ValueError('Tùy chọn bù chuyển động không hợp lệ.')
    if type(options.get('dub_pronunciation', False)) is not bool:
        raise ValueError('Cách đọc tiếng Việt không hợp lệ.')
    if not any(options.get(k, False) for k in ('burn','dub')):
        raise ValueError('Chọn ghi phụ đề hoặc lồng tiếng. Xóa riêng dùng tab Xóa phụ đề gốc.')
    if options.get('target') and not options.get('translation_model','gemini-2.5-flash').strip():
        raise ValueError('Chưa chọn model Gemini.')
    if options.get('remove') and options.get('removal_method')=='pro' and not options.get('region'):
        raise ValueError('Pro cần vùng phụ đề x,y,rộng,cao theo pixel nguồn.')
    region = options.get('region')
    if region is not None and (not isinstance(region, (list, tuple)) or len(region)!=4 or any(type(v) is not int for v in region) or min(region[:2])<0 or min(region[2:])<=0):
        raise ValueError('Vùng phụ đề không hợp lệ.')
    return options


def validate_runtime_options(options, voices, load_key):
    """Revalidate remembered selections before queue creation, not just at edit time."""
    validate_options(options)
    if options.get('target') and options['target'] != options.get('language') and not load_key():
        raise ValueError('Hãy lưu Gemini API key trong Nhận dạng & Dịch trước khi bật dịch hàng loạt.')
    if options.get('dub'):
        available = {v['name'] for v in voices}
        selected = [options.get('voice')]
        if options.get('use_cast_voices', True):
            selected.extend((options.get('voice_map') or {}).values())
        if any(v and v not in available for v in selected):
            raise ValueError('Mẫu giọng đã chọn không còn trong thư viện. Hãy chọn lại giọng.')
    return options


def configure_batch(parent, voices, initial=None):
    from PySide6.QtWidgets import QDialog,QFormLayout,QComboBox,QLineEdit,QDialogButtonBox,QMessageBox,QSpinBox,QWidget,QVBoxLayout,QTabWidget,QScrollArea,QFrame
    d=QDialog(parent); d.setWindowTitle('Cấu hình sản xuất video'); d.resize(680, 540)
    root=QVBoxLayout(d); root.setContentsMargins(10,10,10,10); root.setSpacing(8)
    tabs=QTabWidget(); root.addWidget(tabs,1)
    def page(title):
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        widget=QWidget(); layout=QFormLayout(widget)
        layout.setContentsMargins(10,10,10,10); layout.setSpacing(7)
        layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
        layout.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        scroll.setWidget(widget); tabs.addTab(scroll,title)
        return layout
    form=page('Nhận dạng & Dịch')
    def combo(label, pairs):
        c=QComboBox(); [c.addItem(a,b) for a,b in pairs]; form.addRow(label,c); return c
    from .studio_checkbox import StudioCheckBox
    def check(label, default=False):
        c=StudioCheckBox(label); c.setChecked(default); form.addRow(c); return c
    lang=combo('Ngôn ngữ nguồn',[('Tự động','auto'),('Tiếng Trung','zh'),('Tiếng Anh','en'),('Tiếng Việt','vi'),('Tiếng Nhật','ja'),('Tiếng Hàn','ko')])
    target=combo('Dịch Gemini (online)', [('Không dịch',''),('Tiếng Việt','vi'),('Tiếng Anh','en'),('Tiếng Trung','zh'),('Tiếng Nhật','ja'),('Tiếng Hàn','ko')])
    translation_model=QLineEdit('gemini-2.5-flash'); form.addRow('Model dịch',translation_model)
    target.setToolTip('Gửi nội dung phụ đề tới Google. Cần lưu API key trong Nhận dạng & Dịch. Phụ đề nhập vào được xem là nguyên ngữ nếu bật dịch.')
    translation_model.setEnabled(False)
    target.currentIndexChanged.connect(lambda _:translation_model.setEnabled(bool(target.currentData())))
    recognition=combo('Nhận dạng',[('Thông minh · thích ứng âm học','adaptive'),('Speech-First · Vùng lời nói','speech_first'),('Speech-First · Thêm phân vai','speech_first_speaker'),('Chính xác cũ','precise')])
    model=combo('Model Whisper',[('Small INT8','small'),('Medium INT8','medium'),('Turbo INT8','large-v3-turbo'),('Large-v3 INT8','large-v3')])
    glossary=QLineEdit(); glossary.setPlaceholderText('Tên riêng, thuật ngữ'); form.addRow('Từ khóa ASR',glossary)
    gap=check('Kiểm tra lời thoại bị bỏ sót',True)
    enhancement=combo('Tiền xử lý audio',[('Tự động · kiểm chứng theo vùng','recall_auto'),('Giữ nguyên','off'),('Lọc dải giọng','speech_band'),('Giảm nhiễu nhẹ','noise_light')])
    enhancement.setToolTip('Thông minh: kiểm chứng chọn lọc; Chính xác/Speech-First kiểm chứng đầy đủ. Tắt kiểm tra bỏ sót để không chạy đối chứng phủ lời.')
    normalize=combo('Tương thích audio', [('Giữ nguyên nguồn','off'),('Kiểm tra SBR tự động','auto'),('Luôn chuẩn hóa AAC-LC','always')])
    normalize.setToolTip('Tự động: giải mã kiểm tra toàn bộ audio, chỉ chuẩn hóa khi phát hiện SBR. Nguồn lỗi giải mã sẽ báo lỗi. Chuẩn hóa chỉ hỗ trợ một video và một audio tối đa hai kênh.')
    precise=check('Nhận dạng chính xác',True)
    form=page('Phân vai & Giọng')
    speakers=check('Nhận diện người nói'); dub=check('Lồng tiếng')
    voice=combo('Giọng mặc định',[('Giọng mặc định','')]+[(v['name'],v['name']) for v in voices])
    male=combo('Giọng nhóm nam',[('Dùng mặc định','')]+[(v['name'],v['name']) for v in voices]); female=combo('Giọng nhóm nữ',[('Dùng mặc định','')]+[(v['name'],v['name']) for v in voices])
    mode=combo('Phân vai',[('Theo người nói','speaker'),('Nam/nữ (ước lượng)','gender'),('Kết hợp','combined')])
    count=QSpinBox(); count.setRange(0,12); count.setSpecialValueText('Tự động'); form.addRow('Số người nói',count)
    variant=combo('Model chất giọng',[('Q8 v1 · ổn định','v1'),('Q8 v2 · thử nghiệm','v2')])
    split=check('Sửa cụm người nói (thử nghiệm)')
    split.setToolTip('Chỉ áp dụng với số người nói tự động.')
    if hasattr(parent,'video_speaker_count'):
        count.setValue(parent.video_speaker_count.value())
        variant.setCurrentIndex(max(0,variant.findData(parent.video_classifier_variant.currentData())))
        split.setChecked(parent.video_split_clusters.isChecked())
    mix=check('Giữ âm thanh gốc mức nhỏ')
    use_cast=check('Sử dụng giọng phân vai',True)
    use_cast.setToolTip('Tắt để tạo một giọng, vẫn có thể nhận diện người nói.')
    pronunciation=check('Cách đọc tiếng Việt', parent.video_dub_pronunciation.isChecked() if hasattr(parent, 'video_dub_pronunciation') else False)
    pronunciation.setToolTip('Chuẩn hóa ngày, giờ và đơn vị rõ nghĩa; không sửa phụ đề gốc.')
    quality=check('Đối chứng nội dung TTS trước khi xuất')
    quality.setToolTip('Whisper tiếng Việt; chỉ bật cho lời thoại tiếng Việt. Có thể tăng thời gian xử lý và dừng xuất khi có sai khác.')
    form=page('Xử lý & Xuất')
    burn=check('Ghi phụ đề mới',True); remove=check('Xóa phụ đề gốc')
    method=combo('Phương pháp xóa',[('Tự động · FFmpeg','balanced'),('Pro · Phục hồi hình ảnh','pro')])
    method.setToolTip('Pro dùng OCR/OpenCV, yêu cầu vùng chữ và nguồn CFR; không thay thế chế độ FFmpeg ở tab Xóa phụ đề gốc.')
    roi=QLineEdit(); roi.setPlaceholderText('x,y,rộng,cao (pixel nguồn)'); form.addRow('Vùng chữ (nếu cần)',roi)
    motion=check('Bù chuyển động nền (Pro)',True)
    motion.setToolTip('Chỉ Pro: tận dụng pixel sạch từ tối đa hai khung trước. Có thể tăng thời gian CPU; tắt để dùng Inpainting không gian.')
    encoding=combo('Mã hóa video xuất',[('Cân bằng','balanced'),('Chất lượng cao','quality'),('Dung lượng nhỏ','compact'),('Tương thích','compat')])
    hardware=check('Thử mã hóa phần cứng')
    if initial is not None:
        for control,key in ((lang,'language'),(target,'target'),(recognition,'recognition_mode'),(model,'model_size'),(enhancement,'asr_audio_enhancement'),(voice,'voice'),(mode,'speaker_mode'),(variant,'speaker_classifier_variant'),(encoding,'encoding'),(method,'removal_method')):
            if key in initial:
                index=control.findData(initial[key])
                if index<0 and key=='voice' and initial[key]:
                    control.addItem('Không còn trong thư viện: '+str(initial[key]),initial[key]); index=control.count()-1
                if index>=0: control.setCurrentIndex(index)
        for control,key in ((gap,'asr_gap_recovery'),(precise,'precise_asr'),(speakers,'speakers'),(dub,'dub'),(split,'speaker_split_clusters'),(mix,'mix_original'),(use_cast,'use_cast_voices'),(pronunciation,'dub_pronunciation'),(quality,'dub_quality_check'),(burn,'burn'),(remove,'remove'),(motion,'remove_motion_aware'),(hardware,'hardware')):
            if key in initial: control.setChecked(bool(initial[key]))
        if 'speaker_count' in initial: count.setValue(int(initial['speaker_count']))
        if 'asr_glossary' in initial: glossary.setText(initial['asr_glossary'])
        if 'translation_model' in initial: translation_model.setText(initial['translation_model'])
        normalize.setCurrentIndex(normalize.findData('always' if initial.get('normalize_source_audio') else 'auto' if initial.get('auto_check_source_audio') else 'off'))
        for control,name in ((male,'Nam (ước lượng)'),(female,'Nữ (ước lượng)')):
            index=control.findData((initial.get('voice_map') or {}).get(name,''))
            missing=(initial.get('voice_map') or {}).get(name,'')
            if index<0 and missing:
                control.addItem('Không còn trong thư viện: '+str(missing),missing); index=control.count()-1
            if index>=0: control.setCurrentIndex(index)
        if initial.get('region'): roi.setText(','.join(map(str,initial['region'])))
    def sync_controls():
        quality.setEnabled(dub.isChecked())
        pronunciation.setEnabled(dub.isChecked())
        use_cast.setEnabled(dub.isChecked())
        voice.setEnabled(dub.isChecked()); mix.setEnabled(dub.isChecked())
        mode.setEnabled(speakers.isChecked())
        count.setEnabled(speakers.isChecked())
        variant.setEnabled(speakers.isChecked() and mode.currentData()!='speaker')
        split.setEnabled(speakers.isChecked() and count.value()==0)
        for widget in (male, female): widget.setEnabled(dub.isChecked() and use_cast.isChecked() and speakers.isChecked() and mode.currentData()=='gender')
        method.setEnabled(remove.isChecked()); roi.setEnabled(remove.isChecked())
        motion.setVisible(remove.isChecked() and method.currentData()=='pro')
        motion.setEnabled(remove.isChecked() and method.currentData()=='pro')
        hardware.setEnabled(burn.isChecked())
    for widget in (dub, speakers, remove, burn, use_cast): widget.toggled.connect(sync_controls)
    mode.currentIndexChanged.connect(sync_controls)
    count.valueChanged.connect(sync_controls)
    method.currentIndexChanged.connect(sync_controls)
    sync_controls()
    buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); root.addWidget(buttons); buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject)
    while d.exec()==QDialog.Accepted:
        try:
            region=tuple(int(x.strip()) for x in roi.text().split(',')) if remove.isChecked() and roi.text().strip() else None
            mapping={k:v for k,v in [('Nam (ước lượng)',male.currentData()),('Nữ (ước lượng)',female.currentData())] if v} if mode.currentData()=='gender' and speakers.isChecked() and dub.isChecked() and use_cast.isChecked() else {}
            return validate_runtime_options(dict(dub_pronunciation=dub.isChecked() and pronunciation.isChecked(),use_cast_voices=use_cast.isChecked(),dub_quality_check=dub.isChecked() and quality.isChecked(),normalize_source_audio=normalize.currentData()=='always',auto_check_source_audio=normalize.currentData()=='auto',asr_audio_enhancement=enhancement.currentData(),asr_gap_recovery=gap.isChecked(),asr_glossary=glossary.text().strip(),language=lang.currentData(),target=target.currentData(),translation_model=translation_model.text().strip(),voice=voice.currentData(),voice_map=mapping,speaker_mode=mode.currentData(),speaker_count=count.value(),speaker_classifier_variant=variant.currentData(),speaker_split_clusters=split.isChecked() and count.value()==0,encoding=encoding.currentData(),removal_method=method.currentData(),remove_motion_aware=motion.isChecked(),region=region,burn=burn.isChecked(),dub=dub.isChecked(),speakers=speakers.isChecked(),remove=remove.isChecked(),precise_asr=precise.isChecked(),recognition_mode=recognition.currentData(),model_size=model.currentData(),hardware=hardware.isChecked(),mix_original=mix.isChecked()), voices, parent._load_gemini_key)
        except ValueError as e: QMessageBox.warning(d,'Kiểm tra cấu hình',str(e))
    return None
