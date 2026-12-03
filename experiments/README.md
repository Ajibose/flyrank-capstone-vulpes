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
| fox.jpg | 204×204 | 258 (both sides ≤384) | 1,089 |
| food.jpg | 6000×4000 | 1,548 (6 tiles) | 1,080 |
| fox2.jpg | 4000×6000 | 1,548 (6 tiles) | 1,080 |
| blurry_animal.jpg | 4480×6720 | 1,548 (6 tiles) | 1,080 |
| wolf.jpg | 3905×2587 | 1,548 (6 tiles) | 1,107 |
| dog_reddish.jpg | 5292×3308 | 1,548 (6 tiles) | 1,092 |

Token counts were the same in 2 runs which shows that image token counting is deterministic

**Verdict:** The prrediction failed. food.jpg (6000×4000, about 576× the pixels of fox.jpg) only cost 1,080 tokens which is slightly less than the 204×204 fox (1,089). Cost does not grow with image size

**Finding:** Every image cost between 1,080 and 1,107 image tokens, regardless of dimensions (204×204 up to 6000×4000) and the counts were identical across 2 runs. The docs' tile rule (258 per tile) does not apply to gemini-3.5-flash-lite. it under-predicts small images and over-predicts large ones.

**Open question:** The exact formula is not documented for this model. But i got one hypothesis that fits all 6 measurements: a ~33×33 patch grid reshaped to the image's aspect ratio.

**Decision:** For cost tracking, typically, one should budget ~1,100 input tokens per image. Image size doesn't affect token cost on this model, so I don't need to resize images to save tokens.

## 02 - Vision model response as JSON
**observation**: I noticed that even though, in the prompt that i gave the model, i specified that the model should return json and i even gave it a structure of what it is to return, it indeed returned a text that contains json as the resposne by wrapping it in triple ackticks probably because the way it is trained to always return code in backticks, it also did the same for the response it generated even though the structure i gave it does not contain such. it did that for all 3 runs accross each images(total 18 runs)

Another thing i observed is that the attributes is sometimes a string with each attribute seperated by comma and at times a list of strings

I also observed that subject and category is not consistent for each image across their runs. For example, for the wolf image, it sometimes put Wildlife Photography as the category and for another run, it used just Wildlife. While for the fox image, it used Red fox at the subject for 2 of the runs and just Fox for the remaining run

I also observed that their is no consistency in the format it gives for the confidence,at times it is percentage and other times it is a decimal value between 0 and 1

**my approach to resolve it**: I will write an utility function that checks for the existence of that then strips it away if it exist which i believe should resolve the backticks wrapping issue

For the attributes issue, i believe the issue lies in the prompt i gave it because attribute was specified as string in the structure

For the category problem,i could provide it with a list to choose from and if not in that list, it should choose others  while for subject, i  could also do the same. Though, the best would be to just create an embedding of the subjects then find the similarity between them

**Result**:


| | 02 (basic prompt) | 02b (careful prompt) |
|---|---|---|
| Parsed as JSON (after `remove_wrappers`) | 0 / 18 | 18 / 18 |
| Responses still wrapped in code fences | 18 / 18 | <from grep> / 18 |
| Missing or extra fields | — | 0 / 18 |
| Used only the allowed category words | — | 18 / 18 |
| Distinct `category` values | 11+ | 2 (`animal`, `food`) |
| Images whose `subject` changed between runs | <count from 02> / 6 | 1 / 6 |
| `attributes` returned as a list | some | <from the file> / 18 |
| `confidence` returned as a number | <from 02> | 18 / 18 |

**Verdict:** Giving it a careful prompt containing rules that it must follow fixed most format and vocabulary problems on this sample: every response was parsed and categories went from 11+ spellings to 2 exact values. But 18 calls on 6 clear images shows the prompt *usually* works, not that it *always* will. A batch job making hundreds of calls to the model can hit failures this sample would miss.

**Still open:**
1. **Subject specificity drifts:** food.jpg was "pizza" in 2 runs and "mini pizza" in the last
2. **Confidence carries no genuine information:** The blurry, misty image scored 0.95 having the same confidence score as the sharp wolf and dog photos. All the 18 confidence score were between 0.95 - 0.99. A "flag if confidence < threshold" rule would never flag anything, which breaks Probe 1 (at least one low-confidence image must be flagged).

**Decision:** I belive that enforcing rules in Prompts along is not enough for a production-grade system and i will be looking at that in my next experiment

## 03 - Stuctured Response from model(Schema enforced)
**Observation**: After passing a schema config to the model, it does not wrap the json in triple backticks again

**What changed from 02:** The rules were moved from the prompt into a Pydantic schema which were then sent to the model  API via. The prompt became one short instruction which reduces the input token andResponses are validated with `.model_validate_json` and there was no need to use the utility function that removes the text sorrounding the json 

**Offline check:** Before any API call to the model, 5 bad cases were caught, each by
the intended rules (literal_error, too_short, less_than_equal, extra_forbidden,missing). The extra-field test first passed with json_invalid because my test string was broken JSON, printing the error type exposed it.

**Results:** (18 calls; raw in `results/03_schema_json.jsonl`)

| | 02b (careful prompt) | 03 (schema) |
|---|---|---|
| Valid against the schema | 18/18 (after stripping) | 18/18 (no stripping) |
| Code fences in raw responses | 18/18 | 0/18 |
| Images whose subject changed between runs | 1/6 | 0/6 |
| Confidence range | 0.95–0.99 | 0.95–0.99 |

**Verdict:**: Compared to the careful prompt i used before, the response i got were consitent over the runs. But that still did not solve the confidence score issue

### 03b - Fixing Confidence score
To fix the  confidence score issue (the situation where the model gives a generic score as its confidence of the image subject), i created another field in the response schema, `subject_visibility`, which can only have three values,`["clear", "partial", "poor"]`

**Flag rule:** flag an image if subject_visibility is poor
**Prediction:** i expect the blurry_animal.png to be flagged as partial
**Result**

The blurry_image still gets clear as the subject_visibility which shows one of these two. Either
1. `The model is overly positive about itself`
2. `The image is still considered clear to the model which i will test further by giving it a truly unclear image`

I noted that adding subject_visibility field increased the confidence score of the model across the runs

**Incident during 03b:**
While testing 03b, I ran into an error saying the model is currently experiencing high demands (503 UNAVAILABLE) which shows that i should never trust that just because the code is green from my end, a response will come through. so there should be a exponential retry-backoff while building 

**Retry with a really blurry image** After giving the model really blurry image, `night_animal.jpg`, it gave the subject_visibilty as partial which shows that `2` holds


## 04 - Computing the similarity score between the the text vectors
I used `red fox` as the anchor to measure against every other text. The text measured are
```
TEXTS = [
    "red fox", "Vulpes vulpes", "fox", "arctic fox",
    "gray wolf", "Canis lupus", "shiba inu", "dog",
    "deer", "pizza", "penguin",
]
```

**Prediction**: I expect the cosine similarity between red fox and "Vulpes vulpes to be the highest. i also expect Canis lupus and gray wolf to have the same score

**Result**: Suprisingly, red fox embedding is closer to fox than Vulpes vulpes. fox is ranked fox while Vulpes vulpes ranks second which i guess might be due to the fact that they share wordings and the fact that fox is the general name

**Ranking**
0.926 Vulpes vulpes
0.909 arctic fox
0.848 Canis lupus
0.845 dog
0.844 shiba inu
0.835 deer
0.831 gray wolf
0.806 penguin
0.778 pizza

Canis lupus also score higher than gray wolf, with Canis lupus scoring 0.848 while gray wolf scoring 0.831

## Test images
| File | Pexels photo | Photographer |
|---|---|---|
| fox.jpg | source not recorded | — |
| fox2.jpg | https://www.pexels.com/photo/17093663/ | Abdullah Dawud |
| wolf.jpg | https://www.pexels.com/photo/36169697/ | Jack Borno |
| dog_reddish.jpg | https://www.pexels.com/photo/10670324/ | Mátyás Varga |
| blurry_animal.jpg | https://www.pexels.com/photo/20709047/ | Julius Photography |
| food.jpg | https://www.pexels.com/photo/9993754/ | Diamond Multimedia Films |
| night_animal.jpg | https://www.pexels.com/photo/37140669/ | Gin |