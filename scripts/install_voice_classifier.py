from vnvoice.voice_classifier import install_model, Classifier, SpeechGate
import numpy as np
if __name__ == '__main__':
    print('Model:', install_model())
    print('Kiểm tra ONNX:', Classifier()(np.zeros(16000,dtype=np.float32)))
    print('Kiểm tra VAD:', SpeechGate()(np.zeros(32000,dtype=np.float32)))
