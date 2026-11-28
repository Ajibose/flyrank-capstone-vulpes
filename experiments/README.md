# Experiments

Small tests of model behavior, run before designing each part of Vulpes.
Each entry: question -> prediction -> result -> what it changed in the design.

## Test images
| File | Dimensions | Pexels photo | Photographer |
|---|---|---|---|
| fox.jpg | 204×204 | <link> | <name> |
| fox2.jpg | 4000×6000 | https://images.pexels.com/photos/17093663/pexels-photo-17093663.jpeg | <name> |
| wolf.jpg | 3905×2587 | https://www.pexels.com/photo/36169697/ | Jack Borno |
| dog_reddish.jpg | 5292×3308 |  https://images.pexels.com/photos/10670324/pexels-photo-10670324.jpeg| <name> |
| blurry_animal.jpg | 4480×6720 | https://images.pexels.com/photos/20709047/pexels-photo-20709047.jpeg | <name> |
| food.jpg | 6000×4000 | https://images.pexels.com/photos/9993754/pexels-photo-9993754.jpeg | <name> |

---

## 01 · What does a vision model really give me?
Model: gemini-3.5-flash-lite · Script: `01_structured_output.py`

### 01a · How much does an image cost in tokens?

**Observation:** fox.jpg (204×204) cost 1,089 image tokens. The docs' rule says images less than or equal to 384px on both sides cost 258. So what the docs' says seems to be different from the model's  usage

**Hypotheses:**
Based on the docs from google, the docs says that image below the size of 384pixels will only cost 258 tokens but when i fed an image(fox.jpg)to the model, the usage token for just the image came out has 1089 so based on that, i believe that the model is using a different calculation from what the docs stated

**My prediction (written before running):** if the 204x 204 image cost 1089 then an image with larger pixel like the food.jpg (6000x4000) would cost far more than 1089 tokens which means that larger images will have different token counts from each other. food.jpg has about 570 times as many pixels as fox.jpg which means that it will cost about 620,000 tokens which seems a little too much for just one image. So i thought further that, probably, larger images get resized to become smaller first before being fed to the model, so that means larger images will cost more but not that high

**What would disprove it:** food.jpg costing about the same as fox.jpg (~1,089).

**Results:**
| File | Dimensions | Docs predict | Actual image tokens |
|---|---|---|---|
| (fill in after running) | | | |

**Verdict:** (fill in after running: did the prediction hold?)

**Decision:** (fill in later: what this means for cost tracking)