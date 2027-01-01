# Independent interaction review

[Buyer workspace](https://xli431.github.io/egooddball-benchmark/value.html) · [Video QC](https://huggingface.co/spaces/xli431/EgoOddball) · [Coverage report](https://xli431.github.io/egooddball-benchmark/coverage.html)

For an ordinary delivery, rate clips in Video QC and import visual.json directly in the buyer workspace. Do not import the derived contact-coverage.json summary. It lacks the clip fingerprints required to prevent double counting.

## Prepare two private reviews

Use Python 3.11 in a clean environment. Run these commands from the repository root. Keep all media, packets and outputs in a separate private directory outside the repository. Use authorized H.264 MP4 clips with no audio, verified constant integer FPS, whole seconds and one target per packet. Limit each clip to 60 MB and 300 seconds, and each packet to 80 MB. The preparation script checks decodability and frame count, not capture timing or audio.

```sh
python3 -m pip install -r review-kit/requirements-iq.txt
python3 review-kit/prepare.py --task "Manipulating the black camera" --out ../packet ../clip.mp4
python3 review-kit/detect_iq.py --target "a black camera" --out ../candidates.json ../clip.mp4
```

Both commands accept multiple clip paths. For manual reviews only, install opencv-contrib-python and skip the detector. The optional detector uses MediaPipe Hands and a pinned OWL-ViT revision. It downloads weights at first use. Use --model-dir for a trusted local snapshot. Check licenses before use. Freeze prompts, optional --near-hands cropping, sample selection and detector outputs before viewing labels.

Assign Review-A.html and Review-B.html to different authorized reviewers. Each file embeds the videos. Keep packets separate. Withhold predictions, prices and the other review. Open in Chrome, replay each second, export progress before closing, and export a final JSON after all seconds have been rated. Preserve both files unchanged. The coordinator must verify reviewer identity and independence. Matching packet IDs alone cannot do this.

## Analyze one delivery

Select manifest.json, the two completed JSON exports and optionally candidates.json together. Never upload private files to GitHub. The website calculates in the browser. Enter the total price for those clips only. Repeat with a different alias for a comparable delivery. Use one currency, one review method, comparable tasks and similar capture conditions. No price extrapolation, currency conversion or automatic vendor ranking is performed. The exported JSON contains aliases, prices, derived intervals and disagreement fields. Treat it as confidential.

- **Visible hours** count only fully visible contact in Video QC or mutually agreed clear manipulation in paired review. A paired operation must occupy most of the second. A clear view requires the hand, target and interaction site together for most of the second. Brief events can be missed. Compare costs only within one protocol.
- **Cost** divides the supplied price by visible hours. Zero visible time produces N/A. Unresolved seconds are retained in recording time. Distinct cameras can overlap in wall time. Duplicate hashes cannot detect re-encodes.
- **Automatic flags** sample the start of each second. A positive-area box intersection suggests interaction. A detected hand with no target between two overlapping samples suggests a visibility gap. This retrospective rule needs the next sample. It misses sustained occlusions and confuses missed detections with occlusion. Neither flag establishes contact or changes cost.
- **Validation** compares still presence, interaction and hidden flags separately with agreed known labels. Hidden is evaluated only on agreed operations with agreed view. TP, FP, TN and FN are sample counts. Conflicts and unknown labels are excluded per endpoint. Inspect support before interpreting precision, recall and accuracy. A complete paired run measures agreement with those reviewers on those clips. External validation needs unseen operators and sessions, a locked protocol and uncertainty estimates accounting for clustering.
