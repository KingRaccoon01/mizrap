# Third-party notices

## Basic Pitch

- Copyright 2022 Spotify AB
- https://github.com/spotify/basic-pitch
- License: Apache License 2.0 (full text: [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt))

Files derived from Basic Pitch:

- `mizrap/modeller/nmp.onnx`: the Basic Pitch ICASSP 2022 model (ONNX), included unmodified.
- `mizrap/tespit.py`: a modified numpy adaptation of Basic Pitch's windowing/inference logic
  (`basic_pitch/inference.py`) and note decoding (`basic_pitch/note_creation.py`,
  `output_to_notes_polyphonic`). It was rewritten to run on the ONNX model without TensorFlow,
  librosa or pretty_midi, and adapted to this project's data types.
