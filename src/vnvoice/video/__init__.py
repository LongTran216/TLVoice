"""Video composition, slideshow, and framing facade for VNVoice."""
from .. import output_frame, slideshow_engine
from ..slideshow_engine import (
    build_auto_chapter_manifest,
    build_slideshow_manifest_payload,
    build_youtube_chapters,
    describe_slideshow_timeline,
    export_youtube_pack,
    load_slideshow_manifest,
    render_slideshow_video,
    render_still_image_video,
    suggest_smart_fit,
)
__all__ = [
    'output_frame',
    'slideshow_engine',
    'build_auto_chapter_manifest',
    'build_slideshow_manifest_payload',
    'build_youtube_chapters',
    'describe_slideshow_timeline',
    'export_youtube_pack',
    'load_slideshow_manifest',
    'render_slideshow_video',
    'render_still_image_video',
    'suggest_smart_fit',
]
