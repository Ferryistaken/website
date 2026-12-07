---
layout: post
title: "How to create your own \"smart\" business card for free"
date: 2022-09-14T20:54:00Z
tags: [webdev, blog, software]
words: 487
raw: true
---
<ul><li><a href="#introduction">Introduction</a><ul><li><a href="#showcase">ShowCase</a></li><li><a href="#tutorial">Tutorial</a><ul><li><a href="#step-1-fill-out-your-details-on-enbizcard">Step 1: Fill out your details on enbizcard</a></li><li><a href="#step-2-create-an-account-on-netlify-and-publish-your-business-card-to-the-internet">Step 2: Create an account on Netlify and publish your business card to the internet</a></li><li><a href="#step-3-share-the-qr-code-with-anyone">Step 3: Share the QR code with anyone</a><ul><li><a href="#optional-step-4-get-creative">(Optional) Step 4: Get creative</a></li></ul></li></ul></li></ul></li></ul>
<h1 id="introduction">Introduction</h1>
<p>In this post, I will show you how to achieve 90% of the effect of a service like <a href="https://dotcards.net/">dotcards</a> for free.</p>
<h2 id="showcase">ShowCase</h2>
<p>At the end of this guide, your new business card will look like this:</p>
<table>
<thead>
<tr>
<th>The Website</th>
<th>The Native Contact Card</th>
</tr>
</thead>
<tbody>
<tr>
<td><img src="/assets/posts/open-source-business-card/safari-ss.webp" alt="smart business card ss 1"></td>
<td><img src="/assets/posts/open-source-business-card/native-contact-ss-obfuscated.webp" alt="smart business card ss 2"></td>
</tr>
</tbody>
</table>
<h2 id="tutorial">Tutorial</h2>
<p>There are 3 parts to this project:</p>
<ul>
<li>A way to display your business card.</li>
<li>A way to host the previously created business card on the internet.</li>
<li>A way to share the business card in a <em>smooth</em>, catchy way.</li>
</ul>
<p>And this is how we will hit every check on our list.</p>
<ul>
<li>We will use <a href="https://enbizcard.vishnuraghav.com/">enbizcard</a> to create our business card.</li>
<li>The hosting service is up to the reader’s choice, I use <a href="https://www.netlify.com/">Netlify</a>.</li>
<li>A basic way to share this is to use a QR code, but we can do better.</li>
</ul>
<h3 id="step-1-fill-out-your-details-on-enbizcard">Step 1: Fill out your details on enbizcard</h3>
<p>The first step is to go on the <a href="https://enbizcard.vishnuraghav.com/">enbizcard editor</a> and fill out your details. You can even add things like <a href="https://contact.alessandroferrari.live#Resume">your resume</a>.</p>
<p>You should also <strong>add your business card to a public <a href="https://Github.com">Github</a> repository</strong>.</p>
<h3 id="step-2-create-an-account-on-netlify-and-publish-your-business-card-to-the-internet">Step 2: Create an account on Netlify and publish your business card to the internet</h3>
<p>I have an <a href="/host-a-blog-for-free/#2-push-this-site-to-github">in depth guide on how to publish a website to Netlify</a>.</p>
<p>Once your business card is published, you might choose to <a href="https://docs.netlify.com/domains-https/custom-domains/">change your domain</a> as the default randomized domain isn’t well suited for a sleek introduction.</p>
<h3 id="step-3-share-the-qr-code-with-anyone">Step 3: Share the QR code with anyone</h3>
<p>Enbizcard should have generated a custom QR code that points to your contact card. All you need to do now is tell people to scan the QR code, and they will see your business card on their phones.</p>
<p>This isn’t as sleek as tapping a metal card however, so I added an optional fourth step to make the exchange of contact information <em>smoother</em>.</p>
<h4 id="optional-step-4-get-creative">(Optional) Step 4: Get creative</h4>
<p>There are multiple ways to catch the attention of the person that you’re trying to network with, using a <strong>metal card</strong> is just one of them.</p>
<p>You could:</p>
<ul>
<li>🖨️ 3D Print a QR code using a service like <a href="https://printer.tools/qrcode2stl/">qrcode2stl</a>.</li>
<li>CNC a metal card with a qr code on top, or order one from <a href="https://www.rockdesign.com/business-card-templates/simple-black-metal-business-cards-sophia-do">Rockdesign</a>.</li>
<li>Buy an NFC card and write your website link onto it.</li>
</ul>
<p>Bottom line is: now you have a link pointing to your personal smart business card–find an innovative way to share that link, and it will be easier for people to remember you because of your creativity.</p>
<p>Since the business card is free and open source, you could even edit the HTML to expand it, adding new sections and functionality.</p>
<p>You can check out my business card <a href="https://contact.alessandroferrari.live">here</a></p>
