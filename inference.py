"""CPU-only inference. No network calls, persistence or prompt logging."""
from functools import lru_cache
import json

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


@lru_cache
def session(path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    return ort.InferenceSession(f"weights/{path}.onnx", options, providers=["CPUExecutionProvider"])


@lru_cache
def tokenizer(name):
    tok = Tokenizer.from_file(f"weights/{name}/tokenizer.json")
    tok.no_padding()  # Single-item inference. Pool only actual tokens.
    tok.enable_truncation(max_length=256)
    return tok


def embed(text):
    ids = np.array([tokenizer("mini").encode(text).ids], dtype=np.int64)
    model = session("mini/model_quint8_avx2")
    hidden = model.run(None, {"input_ids": ids, "attention_mask": np.ones_like(ids),
                              "token_type_ids": np.zeros_like(ids)})[0]
    pooled = hidden.mean(axis=1)[0]
    return pooled / np.linalg.norm(pooled)


def vector(text):
    return json.dumps(embed(text).tolist())


def generate(question, body):
    """Constrain FLAN-T5 to complete, verbatim policy sentences.

    The first sentence contains the required action. Permit ending after that
    sentence or adding supporting sentences, never inventing policy text.
    """
    tok = tokenizer("t5")
    prompt = f"Answer the question using only the context. Question: {question} Context: {body}"
    ids = np.array([tok.encode(prompt).ids], dtype=np.int64)
    mask = np.ones_like(ids)
    encoded = session("t5/encoder_model_quantized").run(
        None, {"input_ids": ids, "attention_mask": mask})[0]
    decoder = session("t5/decoder_model_quantized")
    # Fast-forward deterministic token runs. Run the decoder only at branches.
    sentences = body.split(". ")
    options = {}
    for n in range(1, len(sentences) + 1):
        text = ". ".join(sentences[:n]).rstrip(".") + "."
        options[tuple(tok.encode(text, add_special_tokens=False).ids + [1])] = text
    offset = 0
    while len(options) > 1:
        prefix = next(iter(options))
        allowed = {seq[offset] for seq in options}
        if len(allowed) > 1:
            logits = decoder.run(["logits"], {
                "input_ids": np.array([[0, *prefix[:offset]]], dtype=np.int64),
                "encoder_attention_mask": mask,
                "encoder_hidden_states": encoded,
            })[0][0, -1]
            choice = max(allowed, key=lambda token: logits[token])
            options = {seq: text for seq, text in options.items() if seq[offset] == choice}
        offset += 1
    return next(iter(options.values()))
