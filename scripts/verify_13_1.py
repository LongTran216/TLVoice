"""Import and model-file checks; optional real CPU speaker inference."""
import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inference',action='store_true')
    args=parser.parse_args()
    from speechbrain.inference.speaker import EncoderClassifier
    import torch, torchaudio, numpy, sklearn
    print('Python:',sys.executable)
    print('Torch:',torch.__version__,'Torchaudio:',torchaudio.__version__)
    print('NumPy:',numpy.__version__,'scikit-learn:',sklearn.__version__)
    model=ROOT/'models/speechbrain/spkrec-ecapa-voxceleb'
    print('SpeechBrain model:', 'FOUND' if (model/'hyperparams.yaml').is_file() else 'MISSING',model)
    if args.inference:
        if not (model/'hyperparams.yaml').is_file(): raise FileNotFoundError('Download SpeechBrain model first')
        from speechbrain.utils.fetching import LocalStrategy
        encoder=EncoderClassifier.from_hparams(source=str(model),savedir=str(model),local_strategy=LocalStrategy.COPY,run_opts={'device':'cpu'})
        with torch.inference_mode():
            embedding=encoder.encode_batch(torch.randn(1,32000))
        assert embedding.numel()>0 and torch.isfinite(embedding).all()
        print('CPU embedding inference OK:',tuple(embedding.shape))
    return 0
if __name__=='__main__': raise SystemExit(main())
