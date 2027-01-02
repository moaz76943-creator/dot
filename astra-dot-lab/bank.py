from pathlib import Path
import json,csv,re
urls=["https://docs.github.com/en/actions/reference/runners/github-hosted-runners","https://docs.github.com/en/actions/reference/limits","https://threejs.org/docs/pages/MeshPhysicalMaterial.html","https://threejs.org/docs/pages/PMREMGenerator.html","https://ffmpeg.org/ffmpeg-filters.html","https://github.com/KhronosGroup/glTF-Validator","https://www.energy.gov/energysaver/energy-saver-guide-tips-saving-money-and-energy-home","https://www.epa.gov/watersense/fix-leak-week","https://www.energystar.gov/products/refrigerators","https://www.energystar.gov/products/clothes_dryers","https://www.energystar.gov/products/dishwashers","https://www.embree.org/","https://github.com/SYSTRAN/faster-whisper","https://github.com/openvinotoolkit/openvino","https://docs.github.com/en/billing/concepts/product-billing/github-actions","https://www.epa.gov/watersense/watersense-labeled-controllers","https://www.energystar.gov/products/windows_doors_skylights","https://www.energy.gov/energysaver/reducing-electricity-use-and-costs","https://www.epa.gov/watersense/watering-tips"]
ideas="""7|Silent meter|Two hours without water use. Why did the meter move?|عداد يتحرك وجميع المخارج مغلقة
7|Hidden tank leak|Why did clear water turn blue without a flush?|قطرة ملونة تعبر من الخزان للحوض
10|Skip pre-rinse|Does rinsing twice buy you anything?|طبقان متطابقان ومساران للماء بعد إزالة البقايا
18|Runoff|Why is water leaving your lawn?|مقطع تربة ينفذ فيه الماء ببطء ويسيل الفائض
9|Lint screen|Can a nearly invisible film slow airflow?|شبكتان بنفس تدفق الهواء وتراكم مختلف
8|Broken seal|Where does the cold slip out?|شق في حشية مقابل إغلاق محكم
10|Soil sensor|How can a machine tell dishes are dirty?|حجرة استشعار تظهر الفرق بين سائلين
9|Moisture stop|Why run the timer on dry clothes?|حلة تتوقف وأخرى تدور بعد الجفاف التوضيحي
18|Uneven irrigation|Same sprinkler. Why are these cups uneven?|أوعية متماثلة في أماكن مختلفة
9|Heat pump|How does a dryer reuse warm air?|دورة مغلقة تُظهر التكاثف ثم إعادة التسخين
7|Worn flapper|Which tiny part keeps this tank refilling?|سدادة لا تنطبق بالكامل
10|Heated dry|Which stage still uses heat after washing?|نهاية رش الماء وبقاء مرحلة التجفيف
8|Vent clearance|What happens behind a fridge pushed back too far?|فراغ خلفي يضيق مع إبراز مسار الهواء حسب الطراز
9|Spin first|Can the washer save the dryer work?|كمية الماء المطرود قبل التجفيف
15|Rain forecast|Why water a garden in the rain?|مؤقت عادي مقابل وحدة مرتبطة بالطقس
15|Soil sensor irrigation|Does the ground need more water?|مجس في تربتين مختلفتي الرطوبة
7|Shower drip|Where do the drops go after a shower ends?|تجميع قطرات مستمرة بعد إغلاق الصمام
10|Full rack|Does half a load mean half the water?|دورتان لنفس عدد الأطباق مقابل دورة ممتلئة
8|Fridge size|How much empty space are you cooling?|نفس المواد في حجمين مع رجوع لبطاقة الطاقة
9|Condensate|Where does the missing water end up?|تتبع بخار حتى وعاء التكاثف
18|Rain garden|Where does roof water go next?|مزراب ينتهي بسطح صلب مقابل حوض مزروع
8|Door count|Why compare doors before buying?|نماذج أبواب مع حدود تسرب مختلفة
9|Low heat|Can cooler drying take longer?|مقارنة إعدادين مع تجنب تعميم الاستهلاك
18|Slope watering|Why does a hillside need breaks?|تتابع ري وفترة امتصاص مقابل ري متصل
8|Old condenser|Why does dust behind an older fridge matter?|ماكرو للمبادل فقط مع الرجوع لدليل الطراز
9|Delayed start|When can timing change a bill?|نفس الدورة في فترتي تعرفة بشرط وجودها
8|Freezer layout|Can freezer placement change energy use?|نموذجان بنفس السعة وترتيب مختلف
18|Pavement spray|Why is the sidewalk getting watered?|دوران رشاش خارج الحديقة وداخلها
7|Water bill|Can a bill expose a hidden leak?|منحنى استهلاك مادي بأوعية دون مبالغ مختلقة
10|Cycle choice|Do lightly soiled cups need the heavy cycle?|رفان وحملان مختلفان ثم اختيار دورة ملائمة"""
def key(t):return '-'.join(re.findall('[a-z0-9]+',t.lower()))
def screen(topic,aliases,registries):
 required={'dot','muse','scheduled','published','active'}
 if not required<=registries.keys() or any(registries[k] is None for k in required):return 'HOLD'
 terms={key(x) for x in [topic,*aliases]}
 if any(terms.intersection(map(key,registries[k])) for k in required):return 'DUPLICATE'
 return 'REVIEW_MEANING'
if __name__=='__main__':
 data=[x.split('|') for x in ideas.splitlines()];assert len({key(x[1]) for x in data})==len(data)==30
 regs={k:[] for k in ['dot','muse','scheduled','published','active']}
 assert screen('a',[],{})=='HOLD' and screen('a',[],regs)=='REVIEW_MEANING'
 regs['active']=['silent meter'];assert screen('meter',['Silent Meter'],regs)=='DUPLICATE'
 with open('ideas.csv','w',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['editorial_priority','topic','hook_EN','visual_AR','research_lead','status'])
  for i,(j,t,h,v) in enumerate(data):w.writerow([i+1,t,h,v,urls[int(j)],screen(t,[],{})])
