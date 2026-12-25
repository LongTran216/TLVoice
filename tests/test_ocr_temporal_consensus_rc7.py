import numpy as np
from vnvoice.video_ocr import build_cues, outlined_text_image, outlined_reader


def test_noisy_han_line_not_fragmented():
    a='我和谢氏太子爷有过一段校园恋情'
    b='我和谢氏太子节有过一段校园恋情'
    r=build_cues([(0,a,.91),(1,b,.72),(2,'RATS AE',.1),(3,a,.95),(4,b,.75),(5,a,.93)],12,.5)
    assert len(r)==1 and r[0]['text']==a and r[0]['end_ms']==500 and r[0]['review']


def test_stable_new_text_and_numeric_change_preserved():
    a='我和谢氏太子爷有过一段校园恋情'
    b='我和谢氏太子爷有过三段校园恋情'
    r=build_cues([(0,a,.99),(1,a,.99),(2,b,.99),(3,b,.99)],4,1)
    assert [v['text'] for v in r]==[a,b]
    a='我和谢氏太子爷有过1段校园恋情'
    b='我和谢氏太子爷有过3段校园恋情'
    assert len(build_cues([(0,a,.8),(1,b,.8)],4,.5))==2


def test_pure_chinese_noise_and_mixed_english():
    samples=[(0,'他骄傲难驯脾气坏',.92),(1,'Le',.12),(2,'却唯独对我服软',.93)]
    assert len(build_cues(samples,4,.75,language='chi_sim'))==2
    assert len(build_cues(samples,4,.75,language='chi_sim+eng'))==3


def test_filter_white_on_black_and_batch():
    image=np.full((64,200),150,dtype=np.uint8)
    image[20:42,50:80]=0; image[25:37,55:58]=255
    out=outlined_text_image(image)
    assert out[30,56]==0 and out[0,0]==255
    class Reader:
        def __call__(self,image): return int(image[30,56])
        def batch(self,images,cancel=None):return [self(im) for im in images]
    wrapped=outlined_reader(Reader())
    assert wrapped(image)==0 and wrapped.batch([image,image])==[0,0]
