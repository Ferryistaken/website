---
layout: post
title: "Lily58 Pro build log and review"
date: 2020-07-20T22:36:13Z
tags: [hardware, keyboard, soldering]
description: This is a build log of the lily58 Pro split ergo keyboard
image: "/assets/posts/lily58-build-guide-and-review/final.jpg"
my_image_links:
- https://i.imgur.com/nv2TF8t.jpg
- https://i.imgur.com/LipQM3V.jpg
- https://i.imgur.com/FxuaMra.jpg
- https://i.imgur.com/CKK73Lg.jpg
- https://i.imgur.com/tFvaoSu.jpg
- https://i.imgur.com/QGPR1Iz.jpg
- https://i.imgur.com/KMLCmku.jpg
- https://i.imgur.com/oN4zikB.jpg
words: 1502
raw: true
---

<div>
      <ul><li><a href="#before-the-anne-pro-2">Before: The Anne Pro 2</a></li><li><a href="#the-lily58-pro">The Lily58 Pro</a><ul><li><a href="#hotswap-sockets">Hotswap Sockets</a></li></ul></li><li><a href="#the-switches">The switches</a></li><li><a href="#the-keycaps">The Keycaps</a></li></ul></li></ul></li><li><a href="#building-the-keyboard">Building the keyboard</a></li><li><a href="#final-product">Final product</a></li></ul>
      <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="/assets/posts/lily58-build-guide-and-review/final.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="/assets/posts/lily58-build-guide-and-review/final.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

<h2 id="before-the-anne-pro-2">Before: The Anne Pro 2</h2>
<p>My first “nice” keyboard was the Anne Pro 2. I think it’s a very good keyboard. I used it on Mobile, Windows, and even Linux, and apart from some bluetooth problems <a href="https://www.reddit.com/r/AnnePro/search?q=bluetooth%20issues&amp;restrict_sr=1">here and there</a>, it worked flawlessly. <br />
The software is also pretty good, the led customization is ok, but not great, and the macro system allows you to program your keyboard to do anything. The guys at obins even tried to mimic some QMK features, such as <a href="https://beta.docs.qmk.fm/using-qmk/advanced-keycodes/mod_tap">tap</a>.<br />
My only complaint is that on linux the keyboard goes in “sleep mode” every 15 minutes or so, and to wake it up I have to unplug it and plug it back in, which is a major hassle. A quick fix for this is leaving the software open on the “Layout” tab. <br /></p>

<h2 id="the-lily58-pro">The Lily58 Pro</h2>
<div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/LipQM3V.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/LipQM3V.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

<p>Just a month later buying the AP2 I decided that I was going to build my own keyboard. And it was going to be the <a href="https://github.com/kata0510/Lily58">Lily58 Pro</a>. <br />
I came across this keyboard while browsing through the <a href="https://github.com/diimdeep/awesome-split-keyboards">Awesome Split Keyboard List</a> on github. <br />
I chose the lily58 pro over “normal” keyboards or other more popular splits like the <a href="https://github.com/foostan/crkbd">Corne</a> because of this features:</p>
<ul>
  <li>It’s split</li>
  <li>It has led support (although I didn’t end up using any LEDs)</li>
  <li>It supports <a href="https://kono.store/blogs/keyboards/what-is-keyboard-hotswap">Hot swappable sockets</a>. This ended up being more of a hassle than anything else.</li>
  <li>It has <strong><em>screens</em></strong></li>
  <li>It’s vertically <a href="https://blog.roastpotatoes.co/review/2015/09/20/ortholinear-experience-atomic/#what-is-an-ortholinear-keyboard">ortholinear</a></li>
  <li>It runs QMK</li>
</ul>

<p>After choosing the keyboard I searched for a kit online. I found one on <a href="https://www.littlekeyboards.com/">LittleKeyboards</a> and decided to go with that.</p>

<h5 id="hotswap-sockets">Hotswap Sockets</h5>
<p>I ordered the <a href="https://www.littlekeyboards.com/collections/lily58/products/lily58-pro-pcb-kit">pcb</a>, which came with <a href="https://www.kailhswitch.com/info/kailh-switch-pcb-hot-swapping-socket-33463528.html">kailh hot swap sockets</a>. <br />
Using hot swap sockets means that I can change the <a href="https://www.tomsguide.com/us/mechanical-keyboard-switches,review-4154.html">switches</a> on the fly, without having to desolder anything. <br />
Normally using hotswap sockets would have no drawbacks, but my keyboard case had a loose fit, which would be fine if the switches were soldered to the board, but since mine are held “just” by the hotswap sockets, they feel a bit loose. Still, I don’t regret at all going with hotswap sockets, but I think that from now on I won’t be getting any more hotswap boards.</p>

<h4 id="the-switches">The switches</h4>
<p>I didn’t really have that much experience with switches since before buying this keyboard. I had only tried <a href="https://mechanicalkeyboards.com/shop/index.php?l=product_detail&amp;p=1271">Gateron Browns</a> and <a href="https://www.logitechg.com/en-us/innovation/mechanical-switches.html">Romer G Tactiles</a>. I really like the browns because even if they are very light, they have a pretty good tactile bump. I didn’t like the Romer Gs that much because they feel like a mushy Blue switch. <br />
For this build I wanted something which was way heavier that browns, and that gave me a bigger tactile bump, while having a deeper sound. I went with the <a href="https://novelkeys.xyz/products/novelkeys-x-kailh-box-heavy-switches?variant=3747939975208">NovelKeys x Kailh BOX Heavy Burnt Orange</a>. <br /></p>

<div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/oN4zikB.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/oN4zikB.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

<p><em>Burnt orange switches</em></p>

<h4 id="the-keycaps">The Keycaps</h4>
<p>When you think about building a keyboard, you’d probably think that the electronics or the switches are the most expensive part, because they are by far the most complex. So did I. I had no idea that I would be spending more than $20 for the keycaps. When you think about it, they are just colored pieces of plastic, how expensive could they be? <strong><em>Turns out that they are the most expensive part of the keyboard, and by far.</em></strong> <br />
 In my case the keycaps where more than 4x the cost of the second most expensive part of the build, which where the switches. And my keyboard doesn’t even have that many keys. <br />
I decided to go for the <a href="https://pimpmykeyboard.com/dsa-beyond-keyset-sublimated/">DSA “Beyond”</a> ortholinear keycap set, which has a simple typeface, and is pretty colorful. <br /></p>
<div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/tFvaoSu.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/tFvaoSu.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

<div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/FxuaMra.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/FxuaMra.jpg" alt="Lily58 Pro Final Product" title="Lily58 Pro" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

<p><em>DSA Beyond Keycap set</em></p>

<h2 id="building-the-keyboard">Building the keyboard</h2>
<p>Soldering and screwing everything together took me about 6 hours total, which I think is pretty good given the result, and that it was my first “big” project that involved soldering.</p>
<div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/4DN1X8J.mp4" alt="Build timelapse" title="Lily58 Pro Build Timelapse" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/4DN1X8J.mp4" alt="Build timelapse" title="Lily58 Pro Build Timelapse" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

<p><em>Soldering Timelapse w/ dad</em>
This timelapse <em>only</em> shows soldering the <a href="https://en.wikipedia.org/wiki/Diode">diodes</a> on 1 side.</p>

<h2 id="final-product">Final product</h2>

<style>
    .image-gallery {
        display: flex;
        flex-wrap: wrap;
        gap: 15px;  /* Adjust this for the minimal space between images */
        justify-content: space-between;
        align-items: flex-start;
        width: calc(100% + 20vw); /* Extend beyond parent width */
        margin: 0 -10vw; /* Adjust this value to offset the extended width */
        margin-top: 30px;
        margin-bottom: 30px;
    }

    .image-gallery .image-item {
        flex-grow: 1;
        min-width: 40%;  /* Ensure image is at least 60% of its original size */
        box-sizing: border-box;
    }

    .image-gallery .image-item:nth-child(6n+1),
    .image-gallery .image-item:nth-child(6n+2) {
        flex-basis: calc(50% - 1px);  /* for 2 items in the row */
    }

    .image-gallery .image-item:nth-child(6n+3),
    .image-gallery .image-item:nth-child(6n+4),
    .image-gallery .image-item:nth-child(6n+5) {
        flex-basis: calc(33.33% - 1px);  /* for 3 items in the row */
    }

    .image-gallery .image-item a {
        display: block;
        text-align: center;
        text-decoration: none;
        color: #777;
        width: 100%;
    }

    .image-gallery .image-item a img {
        max-width: 100%;
        height: auto;
        display: block;
    }
</style>

<div class="image-gallery">
    
        <div class="image-item">
            <a href="https://i.imgur.com/nv2TF8t.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/nv2TF8t.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/nv2TF8t.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/LipQM3V.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/LipQM3V.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/LipQM3V.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/FxuaMra.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/FxuaMra.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/FxuaMra.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/CKK73Lg.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/CKK73Lg.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/CKK73Lg.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/tFvaoSu.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/tFvaoSu.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/tFvaoSu.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/QGPR1Iz.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/QGPR1Iz.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/QGPR1Iz.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/KMLCmku.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/KMLCmku.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/KMLCmku.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
        <div class="image-item">
            <a href="https://i.imgur.com/oN4zikB.jpg" title="Image">
                <div style="text-align: center;">

  <!-- If javascript is not on. -->
  <noscript>
    <img src="https://i.imgur.com/oN4zikB.jpg" alt="Image" title="" loading="lazy" style="width: auto; height: auto;" />
  </noscript>

  <!-- If javascript is present. -->
  <img data-src="https://i.imgur.com/oN4zikB.jpg" alt="Image" title="" class="blur-up lazyload" style="width: auto; height: auto;" />

</div>

            </a>
        </div>
    
</div>


    </div>
