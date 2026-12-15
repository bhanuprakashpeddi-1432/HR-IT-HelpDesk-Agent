class Capture extends AudioWorkletProcessor {
  process(inputs) {
    const samples = inputs[0][0]
    if (samples) this.port.postMessage(Int16Array.from(samples, x => Math.max(-1, Math.min(x, 1)) * 32767))
    return true
  }
}
registerProcessor('capture', Capture)
