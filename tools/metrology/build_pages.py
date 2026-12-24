"""Pages « Metrology » du site (statiques) : hub, granulométrie + dépistage nano, porosité, guide de la définition UE.

python tools/metrology/build_pages.py  (depuis la racine du dépôt) -> metrology/**/index.html, metrologie/…, metrology/sitemap.xml
Contenu rédigé à la main ici ; les rapports d'exemple sont dans metrology/examples/ : démos synthétiques, et vraies images TEM
sous licence CC BY 4.0 (toujours citer les auteurs, voir samples/CREDITS.txt).
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "site"))
from chrome import footer as site_footer, header as site_header, hreflang_links  # noqa: E402
SITE = "https://jovianlabsstudio.com"
APIFY_PS = "https://apify.com/jovianlabs/sem-tem-particle-size"
APIFY_PO = "https://apify.com/jovianlabs/porosity-analyzer"
APIFY_FI = "https://apify.com/jovianlabs/fiber-diameter-analyzer"
MAIL = "contact@jovianlabsstudio.com"


def page(path, title, desc, body, lang="en", jsonld=None, alt=None, head="", foot=None):
    url = f"{SITE}/{path}"
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    alternates = {h: "/" + p for h, p in (alt or {}).items()}
    alts = hreflang_links(alternates)
    html = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}">{alts}<link rel="icon" href="/assets/favicon.png"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<link rel="stylesheet" href="/assets/style.css">{ld}{head}</head><body>
{site_header(lang, "metrology", alternates)}
<main>{body}</main>
{site_footer(lang, foot or ("Automated image analysis, not an accredited (ISO/IEC 17025) measurement. Not affiliated with the European Commission or any standards body." if lang == "en" else "Analyse d'images automatisée, pas une mesure accréditée (ISO/IEC 17025). Sans lien avec la Commission européenne ni un organisme de normalisation."))}</body></html>"""
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return url


ASIA = ("ja", "zh", "ko")
COST = ("What does it cost?", "1 US dollar per image, never more than 5 US dollars per sample (one run, up to 50 images), billed by "
        "Apify. The demo on synthetic images is free, and Apify's Free plan includes 5 US dollars of usage every month, without a "
        "card, which covers one sample.")
SEND = ("How do I send my images, and who can see them?", "Click Upload new files in the form to pick files on your computer, or "
        "paste direct links. Uploaded files stay private in your own Apify account: to let the tool read them, paste their storage ID "
        "(the code after key-value-stores/ in the links) in the next field. It can read that storage and nothing else. You can delete "
        "the files at any time, and we do not receive a copy.")
PSDI = '<a href="https://data-collections.psdi.ac.uk/records/sgvf0-j3g53">PSDI sgvf0-j3g53</a>'
CCBY = '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'
TEM_PDF = "/metrology/examples/tem-gold-spheres-report.pdf"
SUB = {"hub": "", "ps": "particle-size/", "po": "porosity/", "fi": "fiber-diameter/"}


def alt_for(key):
    return {"en": f"metrology/{SUB[key]}", **{l: f"{l}/metrology/{SUB[key]}" for l in ASIA}}


def app_ld(name, desc, url, apify):
    return {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": name, "description": desc,
            "url": url, "applicationCategory": "ScientificApplication", "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "1.00", "priceCurrency": "USD",
                       "description": "per image, at most 5 USD per sample; demo runs are free"},
            "sameAs": [apify], "publisher": {"@type": "Organization", "name": "Jovian Labs", "url": f"{SITE}/"}}


def faq_ld(pairs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]}


def faq_html(pairs):
    return "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in pairs)


def build():
    urls = []

    # ------------------------------------------------------------------ hub
    body = f"""<h1>Microscopy image analysis, with the uncertainty attached.</h1>
<p class="lede">Upload electron or optical micrographs and get a measurement you can file: statistics with confidence intervals,
automatic quality checks, a control image and a PDF report. Each tool runs on demand, is paid per image, and has a free demo
on synthetic images whose true values are known.</p>
<div class="grid">
<a class="tile" href="/metrology/particle-size/"><div class="k">SEM / TEM · powders & nanoparticles</div>
<div class="t">Particle size & EU nanomaterial screening</div>
<div class="s">D10/D50/D90 with 95% confidence intervals, Feret diameters, and the share of particles at or below 100 nm with a
meets / not met / borderline verdict.</div></a>
<a class="tile" href="/metrology/porosity/"><div class="k">Metallography · AM, castings, coatings</div>
<div class="t">Porosity of polished cross-sections</div>
<div class="s">Area porosity with 95% confidence interval and relative accuracy, pore sizes, largest pores, round vs
lack-of-fusion pores.</div></a>
<a class="tile" href="/metrology/fiber-diameter/"><div class="k">SEM · electrospinning & filters</div>
<div class="t">Fiber diameter</div>
<div class="s">Length-weighted diameter distribution with 95% confidence interval, measured like a CD-SEM line width,
plus beads and fiber alignment.</div></a>
<a class="tile" href="/metrology/scale-check/"><div class="k">Free tool · runs in your browser</div>
<div class="t">SEM scale &amp; pixel-size check</div>
<div class="s">Read the pixel size from Zeiss and Thermo Fisher TIFF metadata, measure the scale bar, cross-check them for a
whole folder and add a clean scale bar. Images never leave your computer.</div></a>
<a class="tile" href="/metrology/eu-nanomaterial-definition/"><div class="k">Guide</div>
<div class="t">The EU nanomaterial definition, explained</div>
<div class="s">What the 2022 Recommendation says, why electron microscopy is used, and how to read a screening result.</div></a>
</div>
<h2>How these tools differ</h2>
<ul>
<li><b>Uncertainty first.</b> Every headline number comes with its confidence interval, and the tools say when a result is too
close to a threshold to conclude.</li>
<li><b>Checks you can see.</b> Each run rates itself green, amber or red on scale consistency, sample size, contrast and more, and
outlines every detected object on a control image.</li>
<li><b>Traceable.</b> The report carries the engine version, parameters and SHA-256 fingerprints of the images: the same images
always give the same numbers.</li>
<li><b>No installation, no licence.</b> Pay per image on Apify, or call the tools from scripts and AI agents through the Apify API
and MCP server.</li>
</ul>
<p class="small">Also on Hugging Face: <a href="https://huggingface.co/spaces/jovianlabs/microscopy-image-analysis">Microscopy
Image Analysis</a>.</p>
<div class="cta"><b>Need a reviewed report?</b><p class="small">A materials imaging scientist can check the outlines and sign the
report. Write to <a href="mailto:{MAIL}">{MAIL}</a>.</p></div>"""
    urls.append(page("metrology/", "Microscopy image analysis tools: particle size, nanomaterial screening, porosity | Jovian Labs",
                     "Online SEM/TEM particle size analysis with EU nanomaterial screening, fiber diameter measurement and porosity "
                     "of polished cross-sections, with confidence intervals, quality checks and PDF reports.", body, alt=alt_for("hub")))

    # ------------------------------------------------------------------ particle size
    faq = [
        ("Which images can I use?", "SEM or TEM images of one sample, all at the same magnification, as TIFF, PNG or JPG, up to 26 "
         "megapixels each. Original Zeiss or Thermo Fisher TIFF files are calibrated from their metadata; otherwise give the scale bar "
         "length or the pixel size."),
        ("Does it work on bright-field TEM images?", "Yes. The tool works out from the images whether the particles are darker or "
         "brighter than the background, and the report says which. You can also set it by hand. Check the control sheet when there is "
         "strong diffraction contrast or a lacey carbon film."),
        ("How many particles should I measure?", "At least 300 for a size distribution and 500 for the nanomaterial screening. The "
         "report shows the precision reached on D50 and how many particles a ±2 % precision would need."),
        ("Is the nanomaterial verdict a regulatory determination?", "No. It screens criterion (a) of the EU definition on the particles "
         "measured, with its uncertainty. It does not assess the volume specific surface area, dimensions below 1 nm or the thickness "
         "of platelets lying flat."),
        SEND, COST,
    ]
    body = f"""<h1>SEM/TEM particle size analysis with EU nanomaterial screening</h1>
<p class="lede">Turn SEM or TEM images into a particle size distribution report, usually in 5 to 30 seconds per image:
D10, D50 and D90 with 95% confidence intervals, minimum and maximum Feret diameters, shape factors, nine automatic quality checks
and a screening against the EU definition of nanomaterial.</p>
<p><a class="btn pro" href="{APIFY_PS}">Run it on Apify</a><a class="btn ghost" href="/metrology/examples/particle-size-demo-report.pdf">Example report (PDF)</a></p>
<h2>EU nanomaterial screening</h2>
<p>Under Commission Recommendation 2022/C 229/01, a material meets criterion (a) when 50% or more of its particles, counted by
number, have at least one external dimension between 1 and 100 nm. Each run reports the share of particles whose minimum Feret
diameter is 100 nm or less, a Wilson confidence interval, a wider interval that adds calibration error and edge blur, the median
minimum Feret, and a verdict: <b>meets</b>, <b>not met</b>, or <b>borderline</b> when the interval includes 50%.
<a href="/metrology/eu-nanomaterial-definition/">Read the guide</a>.</p>
<h2>SEM and TEM, spheres and rods</h2>
<p>Particles can be brighter than the background (SEM, dark-field STEM) or darker (bright-field TEM): the tool works it out from
the images. The pixel size comes from Zeiss or Thermo Fisher metadata, from the scale bar of the data band, graduated Hitachi scales
included, or from a bar drawn on the image. For nanorods, the minimum Feret diameter is the width and the maximum Feret diameter
the length.</p>
<p><img src="/metrology/examples/tem-control-sheet.jpg" alt="Bright-field TEM images of gold nanospheres and nanorods with the
outlines found by the tool" style="max-width:100%;height:auto;border-radius:10px;border:1px solid var(--line)"></p>
<p class="small">Real bright-field TEM images of gold nanoparticles with the outlines found by the tool. Blue: measured. Grey: cut by
the image edge or the scale bar, left out. Images: Andrew Stewart and Natalia Da Silva De Sa, {PSDI}, {CCBY}; reduced, outlines
added. <a href="{TEM_PDF}">Full report on the spheres (PDF)</a>.</p>
<h2>What you get</h2>
<div class="card"><table><thead><tr><th>Output</th><th>Content</th></tr></thead><tbody>
<tr><td>PDF report</td><td>Results and confidence intervals, nanomaterial screening, distribution and cumulative curve, results per
image, quality checks, method, traceability</td></tr>
<tr><td>Per-particle CSV</td><td>Status, equivalent diameter, min/max Feret, aspect ratio, circularity, solidity, position</td></tr>
<tr><td>Control sheet</td><td>Every image with the detected outlines</td></tr>
<tr><td>JSON and dataset row</td><td>All statistics in machine-readable form, for scripts, spreadsheets and AI agents</td></tr>
</tbody></table></div>
<h2>Accuracy</h2>
<ul><li><b>Real TEM images.</b> On four images of gold nanoparticles whose outlines were traced by hand by the authors of the
dataset, 252 of the 255 whole particles were measured; the three others touch the scale bar or the image edge. No fragment was
counted as a particle. The median difference in diameter from the hand-traced outline is −0.4 to +0.9% depending on the image.
These images were also used to tune the tool.</li>
<li><b>Synthetic SEM images with known sizes</b> (the free demo): 580 particles measured for 578 present; D10 +0.7%, D50 +1.2%,
D90 +0.9%.</li>
<li><b>Touching particles</b> (synthetic samples where most particles touch): D50 reads 1 to 3% high, and up to 15% of the particles
are flagged or merged.</li>
<li><b>Nanomaterial screening</b> on five synthetic samples with a known share at or below 100 nm (99%, 72%, 54%, 29%, 14%): measured
within 4 points, always inside the reported interval; the 54% sample is reported as borderline.</li>
<li><b>Limit:</b> particles piled up in several layers (fumed silica, carbon black) cannot be told apart on one image; the
agglomerate check then turns amber or red.</li></ul>
<h2>Control sheet from the demo</h2>
<p><img src="/metrology/examples/particle-size-control-sheet.jpg" alt="Synthetic SEM images with detected particle outlines"
style="max-width:100%;height:auto;border-radius:10px;border:1px solid var(--line)"></p>
<h2>Questions</h2>{faq_html(faq)}
<div class="cta"><b>Try it free</b><p class="small">Open the <a href="{APIFY_PS}">Actor on Apify</a> and press Start with an empty
image list: it analyses three synthetic images and compares the result with the truth.</p></div>"""
    urls.append(page("metrology/particle-size/", "SEM/TEM particle size analysis online, with EU nanomaterial screening | Jovian Labs",
                     "Upload SEM or TEM images and get D10/D50/D90 with 95% confidence intervals, Feret diameters, quality checks, "
                     "a PDF report and an EU nanomaterial definition screening. 1 USD per image, 5 USD max per sample, free demo.",
                     body, jsonld=[app_ld("SEM/TEM Particle Size & Nanomaterial Screening",
                                          "Particle size distribution and EU nanomaterial screening from electron microscope images.",
                                          f"{SITE}/metrology/particle-size/", APIFY_PS), faq_ld(faq)], alt=alt_for("ps")))

    # ------------------------------------------------------------------ porosity
    faq = [
        ("Which images can I use?", "Polished, unetched cross-sections imaged in bright-field optical microscopy or SEM, with pores "
         "darker than the material (or tick the option for bright pores). Give the pixel size, the scale bar length, or send original "
         "Zeiss or Thermo Fisher SEM TIFF files."),
        ("How many fields?", "Five or more, spread over the section. The report gives the relative accuracy reached and how many fields "
         "would bring it to 10%."),
        ("Does it separate gas pores from lack-of-fusion pores?", "It types each pore from its roundness: round (gas or keyhole), "
         "irregular (likely lack of fusion) or intermediate. The thresholds are adjustable because they depend on the alloy and "
         "process; typing on a 2D section is indicative."),
        ("What about mounting resin and uneven lighting?", "Dark regions that run along the field border are excluded from the material, "
         "even when they cover most of the image, as on a thin coating. Uneven illumination is corrected before thresholding."),
        SEND, COST,
    ]
    body = f"""<h1>Porosity analysis of polished cross-sections</h1>
<p class="lede">For metal additive manufacturing, castings, sintered parts and thermal spray coatings: upload micrographs of a
cross-section and get the area porosity with its 95% confidence interval and relative accuracy, the pore size distribution, the
largest pores with their position, the share of round and lack-of-fusion pores, eight quality checks and a PDF report.</p>
<p><a class="btn pro" href="{APIFY_PO}">Run it on Apify</a><a class="btn ghost" href="/metrology/examples/porosity-demo-report.pdf">Example report (PDF)</a></p>
<h2>Built for porosity, not adapted from a generic tool</h2>
<ul>
<li><b>Prudent threshold.</b> Otsu when the pores stand clearly apart from the material, the noise limit of the material otherwise, so
that grain contrast and polishing scratches are not counted as pores when porosity is low. The report states how much the result moves
if the threshold moves.</li>
<li><b>Illumination correction</b> for the darker corners of optical microscopes.</li>
<li><b>Mounting resin excluded</b> instead of being counted as a giant pore.</li>
<li><b>Field statistics</b> as in quantitative metallography: mean, 95% confidence interval, relative accuracy %RA and the number of
fields needed for 10%.</li>
</ul>
<h2>Accuracy on synthetic cross-sections</h2>
<div class="card"><table><thead><tr><th>True porosity</th><th>Measured</th><th>Pores counted</th><th>Largest pore</th></tr></thead><tbody>
<tr><td class="num">0.59%</td><td class="num">0.59%</td><td class="num">29 of 29</td><td class="num">137.0 µm (true 138.6)</td></tr>
<tr><td class="num">2.17%</td><td class="num">2.19%</td><td class="num">104 of 104</td><td class="num">152.7 µm (true 152.8)</td></tr>
<tr><td class="num">6.16%</td><td class="num">6.21%</td><td class="num">244 of 244</td><td class="num">153.7 µm (true 154.0)</td></tr>
</tbody></table></div>
<p class="small">With corners 35% darker, the illumination correction gives 2.17% for a true 2.14%, where a plain threshold reads 1.83%.
On very porous sections, it measures 30.04% for a true 30.04% and 44.91% for a true 45.02%.</p>
<h2>Control sheet from the demo</h2>
<p><img src="/metrology/examples/porosity-control-sheet.jpg" alt="Synthetic cross-sections with pores outlined by type"
style="max-width:100%;height:auto;border-radius:10px;border:1px solid var(--line)"></p>
<h2>Questions</h2>{faq_html(faq)}
<p class="small">Limits: oxides, inclusions or dark phases as dark as pores are counted as pores; preparation artefacts (pull-outs,
smearing) are not detected automatically; a 2D section does not give volume porosity (use CT or the Archimedes method).</p>"""
    urls.append(page("metrology/porosity/", "Porosity analysis online for AM, castings and coatings cross-sections | Jovian Labs",
                     "Measure area porosity from polished cross-section micrographs: porosity % with 95% confidence interval, "
                     "relative accuracy, pore sizes, largest pores, gas vs lack-of-fusion pores and a PDF report.",
                     body, jsonld=[app_ld("Porosity Analyzer for Metallography (AM & Coatings)",
                                          "Area porosity and pore analysis from polished cross-section micrographs.",
                                          f"{SITE}/metrology/porosity/", APIFY_PO), faq_ld(faq)], alt=alt_for("po")))

    # ------------------------------------------------------------------ fibres
    faq = [
        ("Which images can I use?", "SEM images of one sample at the same magnification, with at least 8 pixels across a typical "
         "fiber, as TIFF, PNG or JPG. Original Zeiss or Thermo Fisher TIFF files are calibrated from their metadata; otherwise give "
         "the scale bar length or the pixel size."),
        ("How is the diameter measured?", "At each point of the fiber axis, on the intensity profile perpendicular to the fiber: the "
         "full width at half maximum between the local background and the peak, with sub-pixel interpolation, as a CD-SEM measures a "
         "line width. Crossings, fiber ends and beads are excluded."),
        ("Are beads counted?", "Yes, with a prudent rule: the count is a lower bound, because beads on a crossing or under other "
         "fibers are not counted."),
        ("How does it compare with DiameterJ or manual ImageJ measurements?", "It uses the same idea as DiameterJ (fiber axis and "
         "local width) but measures the width on the grey-level profile instead of a binary mask, weights by length, and gives a "
         "confidence interval from a bootstrap over fiber segments. No installation is needed."),
        SEND, COST,
    ]
    body = f"""<h1>Fiber diameter analysis from SEM images</h1>
<p class="lede">For electrospun nanofiber mats, filter media, nonwovens and scaffolds: upload SEM images and get the length-weighted
diameter distribution with its 95% confidence interval, D10/D50/D90, beads, fiber alignment, eight quality checks and a PDF
report. No more drawing 100 lines by hand.</p>
<p><a class="btn pro" href="{APIFY_FI}">Run it on Apify</a><a class="btn ghost" href="/metrology/examples/fiber-diameter-demo-report.pdf">Example report (PDF)</a></p>
<h2>Measured like a line width, not guessed from a threshold</h2>
<p>Most automatic tools measure fibers on a black-and-white mask, so the result moves with the threshold. Here the fiber axis is
traced, and at each point the width is read on the grey-level profile across the fiber, at half maximum, to a fraction of a pixel.
On isolated fibers 8 to 40 pixels wide it reads within 0.6 pixel of the truth.</p>
<h2>Accuracy on synthetic nanofiber mats</h2>
<div class="card"><table><thead><tr><th>Case</th><th>True mean</th><th>Measured</th><th>95% CI</th></tr></thead><tbody>
<tr><td>Demo, 28 fibers per image</td><td class="num">295 nm</td><td class="num">292 nm</td><td class="num">284–300 nm</td></tr>
<tr><td>Dense mat, 38 fibers per image</td><td class="num">299 nm</td><td class="num">295 nm</td><td class="num">287–304 nm</td></tr>
<tr><td>Thin fibers, about 7 px across</td><td class="num">148 nm</td><td class="num">153 nm</td><td class="num">150–156 nm</td></tr>
<tr><td>Aligned mat</td><td class="num">305 nm</td><td class="num">302 nm</td><td class="num">293–311 nm</td></tr>
</tbody></table></div>
<p class="small">Limit: in very dense mats of thick fibers, fibers partly hidden by others read too thin, and the run flags a large
share of excluded axis.</p>
<h2>Control sheet from the demo</h2>
<p><img src="/metrology/examples/fiber-control-sheet.jpg" alt="Synthetic nanofiber images with measured axes, crossings and beads"
style="max-width:100%;height:auto;border-radius:10px;border:1px solid var(--line)"></p>
<h2>Questions</h2>{faq_html(faq)}"""
    urls.append(page("metrology/fiber-diameter/", "Fiber diameter analysis online from SEM images (electrospinning) | Jovian Labs",
                     "Measure nanofiber diameters from SEM images: length-weighted mean with 95% confidence interval, D10/D50/D90, "
                     "beads and alignment, measured like a CD-SEM line width. 1 USD per image, 5 USD max per sample, free demo.",
                     body, jsonld=[app_ld("Fiber Diameter Analyzer for SEM",
                                          "Fiber diameter distribution, beads and alignment from SEM images of fiber mats.",
                                          f"{SITE}/metrology/fiber-diameter/", APIFY_FI), faq_ld(faq)], alt=alt_for("fi")))

    # ------------------------------------------------------------------ outil gratuit : contrôle d'échelle (navigateur)
    faq = [
        ("Where is the pixel size stored in a Zeiss SEM TIFF?", "In the private TIFF tag 34118 (CZ_SEM), a text block written by "
         "SmartSEM: the line AP_IMAGE_PIXEL_SIZE is followed by \u201cImage Pixel Size = 2.233 nm\u201d. If the image was saved at a "
         "different resolution than it was scanned, DP_IMAGE_STORE gives the stored size and the pixel size must be scaled."),
        ("And in a Thermo Fisher (FEI) TIFF?", "In tag 34682 (or 34680 on older instruments), an INI-style text: the [Scan] section "
         "holds PixelWidth in metres (for example 1.953125e-009) and the [Image] section holds ResolutionX."),
        ("Why cross-check with the scale bar?", "Images get resized, cropped or exported to PNG and lose their metadata; a mismatch "
         "between metadata and bar reveals a wrong file, a resized image or a calibration problem before it ruins a measurement."),
        ("Are my images uploaded?", "No. Everything runs in your browser with JavaScript; the files are read locally and nothing is "
         "sent to a server. You can disconnect from the internet after the page has loaded."),
        ("Which scale bars does it find?", "Solid bars and bars with end ticks in the data band, graduated scales (Hitachi), measured "
         "from the first to the last tick, and white or black bars drawn on the image itself, as on most TEM exports."),
        ("Can it read the number printed next to the bar?", "Not yet: type the bar length once for the whole folder (or leave it "
         "empty for original Zeiss or Thermo Fisher TIFF files, which carry their calibration)."),
    ]
    head = ('<style>#drop{border:2px dashed var(--line);border-radius:14px;padding:26px;text-align:center;background:var(--card)}'
            '#drop.over{border-color:var(--gold)}.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0}'
            '.row input[type=number]{width:110px;padding:6px 8px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink)}'
            '.row select,.row button,td button{padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}'
            'td.st{font-weight:700;text-align:center}td.st.ok{color:var(--ok)}td.st.warn{color:var(--gold)}td.st.bad{color:#d6402a}'
            '#summary{font-weight:600;margin:10px 0}</style>'
            '<script src="/assets/vendor/pako_inflate.min.js" defer></script><script src="/assets/vendor/UTIF.js" defer></script>'
            '<script src="/assets/scale-check.js" defer></script>')
    body = f"""<h1>SEM scale bar &amp; pixel-size check</h1>
<p class="lede">Drop a folder of SEM or TEM images: the page reads the pixel size stored by Zeiss and Thermo Fisher (FEI)
microscopes, finds and measures the scale bar, in the data band or drawn on the image, cross-checks the two, flags mixed magnifications and lets you
download each image with a clean scale bar. <b>Free, and your images never leave your computer.</b></p>
<div id="drop"><p><b>Drop images here</b> or <label style="text-decoration:underline;cursor:pointer">choose files
<input id="files" type="file" multiple accept=".tif,.tiff,.png,.jpg,.jpeg,.bmp" style="display:none"></label></p>
<p class="small">TIFF (8 or 16 bit, uncompressed, LZW or Deflate), PNG, JPG. Original TIFF files keep their calibration.</p></div>
<div class="row"><span>Length printed on the scale bar:</span><input id="barValue" type="number" min="0" step="any" placeholder="e.g. 200">
<select id="barUnit"><option value="nm">nm</option><option value="µm">µm</option><option value="mm">mm</option></select>
<button id="csv" disabled>Download CSV</button><button id="clear">Clear</button><span id="progress" class="small"></span></div>
<div id="summary"></div>
<div class="card"><table><thead><tr><th></th><th>Image</th><th>Size (px)</th><th>Metadata</th><th>Scale bar</th>
<th>From bar</th><th>Field of view</th><th>Check</th><th>Clean bar</th></tr></thead><tbody id="rows"></tbody></table></div>
<p class="small">✓ consistent (metadata and bar within 1 %) · ! check (1 to 3 %, or bar length missing) · ✗ problem (over 3 %, or no
calibration). The PNG button exports the image without the data band and with a clean, round-length scale bar.</p>
<div class="cta"><b>Next step: measure</b><p class="small">Calibrated images can go straight into the
<a href="/metrology/particle-size/">particle size &amp; nanomaterial screening</a>, <a href="/metrology/porosity/">porosity</a> or
<a href="/metrology/fiber-diameter/">fiber diameter</a> tools, which use the same calibration logic.</p></div>
<h2>Questions</h2>{faq_html(faq)}"""
    tool_ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "SEM scale bar & pixel-size check",
               "applicationCategory": "ScientificApplication", "operatingSystem": "Web browser", "url": f"{SITE}/metrology/scale-check/",
               "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
               "publisher": {"@type": "Organization", "name": "Jovian Labs", "url": f"{SITE}/"}}
    urls.append(page("metrology/scale-check/", "SEM scale bar & pixel size checker (Zeiss, Thermo Fisher TIFF) — free, in your browser | Jovian Labs",
                     "Read the pixel size from Zeiss and Thermo Fisher SEM TIFF metadata, measure the scale bar, cross-check a whole "
                     "folder and export images with a clean scale bar. Free; images never leave your computer.",
                     body, jsonld=[tool_ld, faq_ld(faq)], head=head))

    # ------------------------------------------------------------------ guide EN / FR
    alt = {"en": "metrology/eu-nanomaterial-definition/", "fr": "metrologie/definition-nanomateriau-ue/"}
    body = f"""<h1>The EU definition of nanomaterial, and how to screen a powder with electron microscopy</h1>
<p class="lede">A practical reading of Commission Recommendation 2022/C 229/01 of 10 June 2022, for R&amp;D and product stewardship
teams. Not legal advice: sector regulations (cosmetics, food, biocides, REACH) have their own texts and guidance.</p>
<h2>What the definition says</h2>
<p>A nanomaterial is a natural, incidental or manufactured material consisting of solid particles, on their own or as identifiable
constituent particles in aggregates or agglomerates, where <b>50% or more of the particles in the number-based size distribution</b>
meet at least one condition:</p>
<ul><li>(a) one or more external dimensions between 1 nm and 100 nm;</li>
<li>(b) an elongated shape (rod, fibre, tube) with two external dimensions below 1 nm and the other above 100 nm;</li>
<li>(c) a plate-like shape with one external dimension below 1 nm and the others above 100 nm.</li></ul>
<p>Particles with at least two orthogonal external dimensions above 100 µm need not be considered, and a material with a volume
specific surface area below 6 m²/cm³ is not a nanomaterial.</p>
<h2>Why electron microscopy</h2>
<p>The criterion counts particles by number and looks at their smallest dimension, including particles inside agglomerates.
Electron microscopy sees individual particles and their shape, which is why it is a reference method. On an image, the smallest
external dimension is approximated by the <b>minimum Feret diameter</b>, the smallest width of the particle's projection.</p>
<h2>Reading a screening result</h2>
<ul><li><b>Count enough particles.</b> The EU NanoDefine project recommends at least 500 for electron microscopy.</li>
<li><b>Look at the interval, not just the percentage.</b> A result of 55% with an interval from 44% to 66% does not settle the
question; a result of 95% with an interval from 91% to 98% does.</li>
<li><b>Know what pushes the number down.</b> Particles below the detection limit, particles hidden in agglomerates and platelets
lying flat (their thickness is not seen) all make a material look less “nano” than it is.</li></ul>
<div class="cta"><b>Screen your images</b><p class="small">The <a href="/metrology/particle-size/">particle size tool</a> reports
the share of particles at or below 100 nm, its uncertainty and a meets / not met / borderline verdict, with a PDF report.
1 USD per image, 5 USD max per sample, free demo.</p></div>
<p class="small">Version française : <a href="/metrologie/definition-nanomateriau-ue/">la définition européenne des nanomatériaux</a>.</p>"""
    urls.append(page(alt["en"], "EU nanomaterial definition (2022) explained, and how to screen with SEM/TEM | Jovian Labs",
                     "What Commission Recommendation 2022/C 229/01 says (50% of particles by number with a dimension of 1–100 nm), "
                     "why electron microscopy is used, and how to read a nanomaterial screening result.", body, alt=alt))
    body = f"""<h1>La définition européenne des nanomatériaux, et comment dépister une poudre au microscope électronique</h1>
<p class="lede">Une lecture pratique de la recommandation de la Commission 2022/C 229/01 du 10 juin 2022, pour les équipes R&amp;D
et réglementaires. Ce n'est pas un avis juridique : les réglementations sectorielles (cosmétiques, alimentation, biocides, REACH)
ont leurs propres textes.</p>
<h2>Ce que dit la définition</h2>
<p>Un nanomatériau est un matériau naturel, formé accidentellement ou manufacturé, constitué de particules solides, isolées ou
constitutives identifiables d'agrégats ou d'agglomérats, dont <b>50 % ou plus des particules, dans la distribution en nombre</b>,
remplissent au moins une condition :</p>
<ul><li>(a) une ou plusieurs dimensions externes comprises entre 1 et 100 nm ;</li>
<li>(b) une forme allongée (bâtonnet, fibre, tube) dont deux dimensions externes sont inférieures à 1 nm et l'autre supérieure à 100 nm ;</li>
<li>(c) une forme de plaquette dont une dimension externe est inférieure à 1 nm et les autres supérieures à 100 nm.</li></ul>
<p>Les particules dont au moins deux dimensions externes orthogonales dépassent 100 µm ne sont pas prises en compte, et un matériau
dont la surface spécifique en volume est inférieure à 6 m²/cm³ n'est pas un nanomatériau.</p>
<h2>Pourquoi la microscopie électronique</h2>
<p>Le critère compte les particules en nombre et regarde leur plus petite dimension, y compris dans les agglomérats. La microscopie
électronique voit les particules une à une et leur forme : c'est une méthode de référence. Sur une image, la plus petite dimension
externe est approchée par le <b>Feret minimal</b>, la plus petite largeur de la projection de la particule.</p>
<h2>Lire un résultat de dépistage</h2>
<ul><li><b>Compter assez de particules.</b> Le projet européen NanoDefine recommande au moins 500 particules en microscopie électronique.</li>
<li><b>Regarder l'intervalle, pas seulement le pourcentage.</b> 55 % avec un intervalle de 44 à 66 % ne tranche pas ; 95 % avec un
intervalle de 91 à 98 % tranche.</li>
<li><b>Savoir ce qui fait baisser le chiffre.</b> Les particules sous la limite de détection, celles cachées dans les agglomérats et
les plaquettes vues à plat (leur épaisseur n'est pas visible) font paraître un matériau moins « nano » qu'il ne l'est.</li></ul>
<div class="cta"><b>Dépister vos images</b><p class="small">L'<a href="/metrology/particle-size/">outil de granulométrie</a> donne la
part de particules ≤ 100 nm, son incertitude et un verdict « atteint / non atteint / proche du seuil », avec un rapport PDF en
français. 1 USD par image, démonstration gratuite.</p></div>
<p class="small">English version: <a href="/metrology/eu-nanomaterial-definition/">the EU nanomaterial definition explained</a>.</p>"""
    urls.append(page(alt["fr"], "Définition européenne des nanomatériaux (2022) : explication et dépistage au MEB/MET | Jovian Labs",
                     "Ce que dit la recommandation 2022/C 229/01 (50 % des particules en nombre avec une dimension de 1 à 100 nm), "
                     "pourquoi la microscopie électronique, et comment lire un résultat de dépistage.", body, lang="fr", alt=alt))

    urls += build_asia()
    today = dt.date.today().isoformat()
    sm = "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    (ROOT / "metrology" / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    return urls


def build_asia():
    """Hub et pages des 3 outils en japonais, chinois et coréen (textes : i18n_metro.py)."""
    from i18n_metro import T
    urls = []
    img = 'style="max-width:100%;height:auto;border-radius:10px;border:1px solid var(--line)"'
    li = lambda xs: "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
    for lang in ASIA:
        L, c = T[lang], T[lang]["common"]
        u = lambda k: f"/{lang}/metrology/{SUB[k]}"
        btns = lambda apify, pdf: (f'<p><a class="btn pro" href="{apify}">{c["run"]}</a>'
                                   f'<a class="btn ghost" href="/metrology/examples/{pdf}">{c["ex"]}</a></p>')
        # hub
        h = L["hub"]
        hrefs = [u("ps"), u("po"), u("fi"), "/metrology/scale-check/"]
        tiles = "".join(f'<a class="tile" href="{href}"><div class="k">{k}</div><div class="t">{t}</div><div class="s">{d}</div></a>'
                        for href, (k, t, d) in zip(hrefs, h["tiles"]))
        body = (f'<h1>{h["h1"]}</h1><p class="lede">{h["lede"]}</p><div class="grid">{tiles}</div>'
                f'<h2>{h["diff_h"]}</h2>{li(h["diff"])}'
                f'<p class="small">{h["hf"]}<a href="https://huggingface.co/spaces/jovianlabs/microscopy-image-analysis">Microscopy Image Analysis</a></p>'
                f'<div class="cta"><b>{h["cta_h"]}</b><p class="small">{h["cta_t"].format(mail=f"<a href=mailto:{MAIL}>{MAIL}</a>")}</p></div>')
        urls.append(page(f"{lang}/metrology/", h["title"], h["desc"], body, lang=lang, alt=alt_for("hub"), foot=c["foot"]))
        # granulométrie
        t = L["ps"]
        rows = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in t["out_rows"])
        body = (f'<h1>{t["h1"]}</h1><p class="lede">{t["lede"]}</p>{btns(APIFY_PS, "particle-size-demo-report.pdf")}'
                f'<h2>{t["nano_h"]}</h2><p>{t["nano_p"].format(guide="/metrology/eu-nanomaterial-definition/")}</p>'
                f'<h2>{t["tem_h"]}</h2><p>{t["tem_p"]}</p><p><img src="/metrology/examples/tem-control-sheet.jpg" alt="{t["tem_alt"]}" {img}></p>'
                f'<p class="small">{t["tem_cap"].format(psdi=PSDI, cc=CCBY)} <a href="{TEM_PDF}">{t["tem_rep"]}</a></p>'
                f'<h2>{t["out_h"]}</h2><div class="card"><table><thead><tr><th>{t["out_th"][0]}</th><th>{t["out_th"][1]}</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div><h2>{t["acc_h"]}</h2>{li(t["acc"])}'
                f'<h2>{c["sheet_h"]}</h2><p><img src="/metrology/examples/particle-size-control-sheet.jpg" alt="{t["alt"]}" {img}></p>'
                f'<h2>{c["faq_h"]}</h2>{faq_html(t["faq"])}'
                f'<div class="cta"><b>{t["try_h"]}</b><p class="small">{t["try_t"].format(apify=APIFY_PS)}</p></div>')
        urls.append(page(f"{lang}/metrology/particle-size/", t["title"], t["desc"], body, lang=lang, alt=alt_for("ps"), foot=c["foot"],
                         jsonld=[app_ld("SEM/TEM Particle Size & Nanomaterial Screening", t["desc"], f"{SITE}/{lang}/metrology/particle-size/",
                                        APIFY_PS), faq_ld(t["faq"])]))
        # porosité
        t = L["po"]
        data = [("0.59%", "0.59%", 29, "137.0", "138.6"), ("2.17%", "2.19%", 104, "152.7", "152.8"), ("6.16%", "6.21%", 244, "153.7", "154.0")]
        po, pc = ("(", ")") if lang == "ko" else ("（", "）")
        rows = "".join(f'<tr><td class="num">{a}</td><td class="num">{b}</td><td class="num">{n} {t["of"]} {n}</td>'
                       f'<td class="num">{m} µm {po}{t["true"]} {tv}{pc}</td></tr>' for a, b, n, m, tv in data)
        body = (f'<h1>{t["h1"]}</h1><p class="lede">{t["lede"]}</p>{btns(APIFY_PO, "porosity-demo-report.pdf")}'
                f'<h2>{t["built_h"]}</h2>{li(t["built"])}'
                f'<h2>{t["acc_h"]}</h2><div class="card"><table><thead><tr>{"".join(f"<th>{x}</th>" for x in t["acc_th"])}</tr></thead>'
                f'<tbody>{rows}</tbody></table></div><p class="small">{t["acc_note"]}</p>'
                f'<h2>{c["sheet_h"]}</h2><p><img src="/metrology/examples/porosity-control-sheet.jpg" alt="{t["alt"]}" {img}></p>'
                f'<h2>{c["faq_h"]}</h2>{faq_html(t["faq"])}<p class="small">{t["limits"]}</p>')
        urls.append(page(f"{lang}/metrology/porosity/", t["title"], t["desc"], body, lang=lang, alt=alt_for("po"), foot=c["foot"],
                         jsonld=[app_ld("Porosity Analyzer for Metallography (AM & Coatings)", t["desc"], f"{SITE}/{lang}/metrology/porosity/",
                                        APIFY_PO), faq_ld(t["faq"])]))
        # fibres
        t = L["fi"]
        data = [("295 nm", "292 nm", "284–300 nm"), ("299 nm", "295 nm", "287–304 nm"), ("148 nm", "153 nm", "150–156 nm"),
                ("305 nm", "302 nm", "293–311 nm")]
        rows = "".join(f'<tr><td>{case}</td><td class="num">{a}</td><td class="num">{b}</td><td class="num">{ci}</td></tr>'
                       for case, (a, b, ci) in zip(t["cases"], data))
        body = (f'<h1>{t["h1"]}</h1><p class="lede">{t["lede"]}</p>{btns(APIFY_FI, "fiber-diameter-demo-report.pdf")}'
                f'<h2>{t["how_h"]}</h2><p>{t["how_p"]}</p>'
                f'<h2>{t["acc_h"]}</h2><div class="card"><table><thead><tr>{"".join(f"<th>{x}</th>" for x in t["acc_th"])}</tr></thead>'
                f'<tbody>{rows}</tbody></table></div><p class="small">{t["acc_note"]}</p>'
                f'<h2>{c["sheet_h"]}</h2><p><img src="/metrology/examples/fiber-control-sheet.jpg" alt="{t["alt"]}" {img}></p>'
                f'<h2>{c["faq_h"]}</h2>{faq_html(t["faq"])}')
        urls.append(page(f"{lang}/metrology/fiber-diameter/", t["title"], t["desc"], body, lang=lang, alt=alt_for("fi"), foot=c["foot"],
                         jsonld=[app_ld("Fiber Diameter Analyzer for SEM", t["desc"], f"{SITE}/{lang}/metrology/fiber-diameter/", APIFY_FI),
                                 faq_ld(t["faq"])]))
    return urls


if __name__ == "__main__":
    build()  # 1re passe : crée les pages traduites (les liens du menu vers elles n'existent qu'ensuite)
    for u in build():
        print(u)
