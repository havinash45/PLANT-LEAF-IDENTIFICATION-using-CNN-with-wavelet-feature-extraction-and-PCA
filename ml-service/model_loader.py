import io
import os
import threading
import numpy as np
from PIL import Image

# Default class names when no trained model - placeholder only
DEFAULT_CLASS_NAMES = ["Unknown_Plant"]
_interpreter_lock = threading.Lock()


def _get_tflite_interpreter_class():
    """Import lightweight LiteRT interpreter, falling back to TensorFlow Lite."""
    try:
        from ai_edge_litert.interpreter import Interpreter
        return Interpreter
    except ImportError:
        try:
            import tensorflow as tf
            return tf.lite.Interpreter
        except ImportError:
            return None


def _load_class_names(base):
    class_names_file = os.path.join(base, 'models', 'class_names.txt')
    if os.path.exists(class_names_file):
        with open(class_names_file, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    return DEFAULT_CLASS_NAMES


def load_model():
    """
    Load the trained plant identification model.
    Prefers plant_classifier.tflite (lightweight LiteRT/TFLite runtime for serverless deployment).
    Falls back to plant_classifier.h5 or nematode_classifier.h5 when TensorFlow is installed.
    """
    base = os.path.dirname(__file__)
    tflite_path = os.path.join(base, 'models', 'plant_classifier.tflite')

    if os.path.exists(tflite_path):
        Interpreter = _get_tflite_interpreter_class()
        if Interpreter is not None:
            interpreter = Interpreter(model_path=tflite_path)
            interpreter.allocate_tensors()
            return interpreter, _load_class_names(base)

    h5_path = os.path.join(base, 'models', 'plant_classifier.h5')
    if not os.path.exists(h5_path):
        h5_path = os.path.join(base, 'models', 'nematode_classifier.h5')

    if os.path.exists(h5_path):
        try:
            from tensorflow import keras
            model = keras.models.load_model(h5_path, compile=False)
            return model, _load_class_names(base)
        except ImportError:
            pass

    print("Warning: No trained model/runtime found. Run: python train_model.py")
    return None, DEFAULT_CLASS_NAMES


def preprocess_image(image_bytes):
    """
    Preprocess image for model input.
    Resizes to 224x224 and normalizes pixel values.
    """
    image = Image.open(io.BytesIO(image_bytes))
    if image.mode != 'RGB':
        image = image.convert('RGB')

    # Use Pillow bilinear resize so serverless inference does not require OpenCV
    image_resized = image.resize((224, 224), Image.Resampling.BILINEAR)
    image_normalized = np.asarray(image_resized, dtype=np.float32) / 255.0
    return np.expand_dims(image_normalized, axis=0)


def predict_plant(model, processed_image, class_names):
    """
    Predict plant/class from preprocessed image.
    Returns plant name (for API as plantName) and confidence score.
    """
    if model is None:
        return DEFAULT_CLASS_NAMES[0], 0.0

    if hasattr(model, 'invoke'):
        input_details = model.get_input_details()
        output_details = model.get_output_details()
        with _interpreter_lock:
            model.set_tensor(input_details[0]['index'], processed_image.astype(input_details[0]['dtype']))
            model.invoke()
            predictions = model.get_tensor(output_details[0]['index'])
    else:
        predictions = model.predict(processed_image, verbose=0)

    top_index = int(np.argmax(predictions[0]))
    confidence = float(predictions[0][top_index])
    name = class_names[top_index] if top_index < len(class_names) else "Unknown"
    return name, confidence
