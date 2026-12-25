
## RC7 OCR batch recovery
- Retry ambiguous TSV groups individually; preserve ordering and cancellation.
- RapidOCR ModelType enum and filtered installer constraints.
- 18 targeted tests passed on Linux, including simulated incomplete batch with real individual Tesseract inference. Windows and RapidOCR inference not verified.
