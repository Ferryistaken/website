---
layout: post
title: "Host a Blog/Website with custom domain for free"
date: 2020-09-21T10:39:13Z
tags: [writing, unix, webdev, ide, coding, git]
description: How to host a website, with a custom domain completely for free
words: 993
raw: true
---

<div>
      <ul><li><a href="#host-any-website-with-a-custom-domain-completely-for-free">Host any website with a <em>custom</em> domain completely for free</a></li><li><a href="#general-steps">General Steps:</a></li><li><a href="#walkthrough">Walkthrough</a><ul><li><a href="#now-im-going-to-describe-how-to-create-host-and-deploy-your-own-blog-for-free">Now I’m going to describe how to create, host and deploy your own blog for free</a></li></ul></li><li><a href="#prerequisites">Prerequisites</a></li><li><a href="#tools-needed">Tools needed</a></li><li><a href="#1-create-your-website">1. Create your website</a></li><li><a href="#2-push-this-site-to-github">2. Push this site to Github</a></li><li><a href="#3-create-a-netlify-account">3. Create a Netlify account</a></li><li><a href="#4-get-your-free-domain">4. Get your free domain</a></li><li><a href="#5-set-up-your-domain-with-netlify">5. Set up your domain with Netlify</a></li></ul></li><li><a href="#caveats">Caveats</a></li></ul>
      <h1 id="host-any-website-with-a-custom-domain-completely-for-free">Host any website with a <em>custom</em> domain completely for free</h1>
<p>Today I’m going to tell you how I used free services to host <a href="https://alessandroferrari.live">my blog</a> completely for free.<br />
On top of that, the hosting is handled by a third party, so I don’t have to worry about servers which are open to the internet, and, <em>of course</em>, <strong>completely for free</strong>.<br />
If that wasn’t enough, I don’t even have to worry about deploys, since <strong>every time I push my site to github, it gets automatically updated and published to the internet</strong>, <em>almost</em> in real time.<br />
I chose to host a blog on it, but you could <strong>host any html page</strong> on it, and here is how:</p>

<h1 id="general-steps">General Steps:</h1>
<ul>
  <li>Build a website
    <ul>
      <li>The first thing you need to host a website, <em>is a website</em>. You could code it completely yourself, or use a <a href="https://www.netguru.com/blog/what-are-static-site-generators">SSG</a>, like <a href="https://jekyllrb.com/">Jekyll</a> - <em>which is what I use.</em></li>
      <li><em>A static site generator turns some type of markup language(like markdown) into valid html pages</em>
  Any valid html will do</li>
    </ul>
  </li>
  <li>Put the website on github(or any other major VCS platform).</li>
  <li>Set up a <a href="https://netlify.com/">Netlify</a> account, and connect it to your Github(or other vcs) repository containing your website.
    <ul>
      <li>You will need to setup build settings in order to publish your website on every git push.</li>
    </ul>
  </li>
  <li>Now you have 2 choices:
    <ul>
      <li><strong>1</strong> You already have a registered domain
        <ul>
          <li>If you already have a registered domain just setup your netlify deploy to use that as a domain</li>
        </ul>
      </li>
      <li><strong>2</strong> You don’t already have a registered domain
        <ul>
          <li>Go on <a href="https://www.freenom.com/en/index.html?lang=en">Freenom</a> and search for a domain that you like, then “buy” it, and register that domain on netlify</li>
        </ul>
      </li>
    </ul>
  </li>
</ul>

<h1 id="walkthrough">Walkthrough</h1>
<h3 id="now-im-going-to-describe-how-to-create-host-and-deploy-your-own-blog-for-free">Now I’m going to describe how to create, host and deploy your own blog for free</h3>

<h2 id="prerequisites">Prerequisites</h2>
<ol>
  <li>Know a bit of markdown (it really isn’t that hard, and it can always be useful)</li>
  <li>Know how to use github (on a basic level)</li>
</ol>

<h2 id="tools-needed">Tools needed</h2>
<ol>
  <li>Install <a href="https://jekyllrb.com/">Jekyll</a>, you could use any other SSG, in this guide I’m going to use jekyll</li>
  <li>Install <a href="https://gitforwindows.org/">Git</a>, if you are following this guide you should already be familiar with it</li>
</ol>

<h2 id="1-create-your-website">1. Create your website</h2>
<p><img src="https://jekyllrb.com/img/logo-2x.png" alt="jekyll logo" width="200" style="text-align: center" />  You could create your own site from scratch using html, but it honestly isn’t a viable choice if you are looking to create a blog, because it’s going to get harder the more content you have.<br />
In this tutorial we are going to use Jekyll, a static site generator.
So if you don’t already have it, go ahead and <a href="https://jekyllrb.com/docs/installation/">download Jekyll</a>.<br />
Follow the <a href="https://jekyllrb.com/docs/">Quick Start Guide</a> to create your first blog, for now just do a bare post to test your blog. In short once you finished installing jekyll run this in a command prompt:</p>
<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nv">$ </span>bundle <span class="nb">install </span>jekyll <span class="c"># installing jekyll in your machine</span>
<span class="nv">$ </span>jekyll new my-site <span class="o">&amp;&amp;</span> <span class="nb">cd </span>my-site <span class="c"># create new jekyll project</span>
</code></pre></div></div>

<p>Once you’ve done with creating your placeholder post, run</p>
<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nv">$ </span>bundle <span class="nb">exec </span>jekyll serve <span class="nt">--host</span> 0.0.0.0
</code></pre></div></div>
<p>In the same directory of the blog. This way you will have hot reload for each change, and by adding <code class="language-plaintext highlighter-rouge">--host 0.0.0.0</code> you can test your site even on other devices on the same network.</p>

<blockquote>
  <p>If you actually want to use this blog you might want to take a look at <a href="https://jekyllrb.com/docs/themes/">Jekyll Themes</a> instead of going for the default one.</p>
</blockquote>

<h2 id="2-push-this-site-to-github">2. Push this site to Github</h2>
<p>Go to <a href="https://github.com">Github</a> and create an account/log in, then from <a href="https://github.com">your dashboard</a> click on <code class="language-plaintext highlighter-rouge">New</code> to create a new repo. Go back to your blog’s directory and type this in a command line:</p>
<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nv">$ </span>git init <span class="c"># initializing project folder</span>
<span class="nv">$ </span>git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPO.git <span class="c"># change UPPERCASE with your own!</span>
<span class="nv">$ </span>git add <span class="nt">-A</span> <span class="o">&amp;&amp;</span> git commit <span class="nt">-m</span> <span class="s2">"Initialize"</span> <span class="o">&amp;&amp;</span> git push <span class="nt">-u</span> origin master <span class="c"># push code to github</span>
</code></pre></div></div>

<h2 id="3-create-a-netlify-account">3. Create a Netlify account</h2>
<p><img src="https://external-content.duckduckgo.com/iu/?u=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2Fthumb%2Fb%2Fb8%2FNetlify_logo.svg%2F220px-Netlify_logo.svg.png&amp;f=1&amp;nofb=1" alt="netlify logo" style="text-align: center" />
Go to <a href="https://netlify.com">netlify.com</a> and, if you don’t already have an account, register, then connect netlify to your Github/Gitlab/BitBucket account.
After you do this go to <a href="https://netlify.com">netlify</a> dashboard, and following this step.</p>

<ol>
  <li>Click <code class="language-plaintext highlighter-rouge">new site from git</code>, then choose <code class="language-plaintext highlighter-rouge">Github</code> or whatever else you chose as your VCS.</li>
  <li>Choose the repo which contains your newly created blog.</li>
  <li>Netlify is smart enough to configure everything automatically, so we don’t really need to configure the build settings.</li>
  <li>Click <code class="language-plaintext highlighter-rouge">Deploy site</code></li>
</ol>

<p>Your site should now be live, but the domain is a random mess of words.</p>

<h2 id="4-get-your-free-domain">4. Get your free domain</h2>
<p>Go to <a href="https://www.freenom.com/en/index.html?lang=en">Freenom</a> and find a domain that you like. Technically you could get more than 1, but please don’t do that as that site can only exist if the userbase is able to regulate themselves. As you can probably see I chose <code class="language-plaintext highlighter-rouge">https://alessandroferrari.live</code>.</p>

<h2 id="5-set-up-your-domain-with-netlify">5. Set up your domain with Netlify</h2>
<p>Now all you need to do is go on your project dashboard on <a href="https://app.netlify.com">Netlify</a>, click on <code class="language-plaintext highlighter-rouge">Domain Settings</code>, then <code class="language-plaintext highlighter-rouge">Add Custom Domain</code>, and follow the simple process to register your newly acquired domain as a valid one for netlify.</p>

<h1 id="caveats">Caveats</h1>
<ul>
  <li>You probably won’t find any <code class="language-plaintext highlighter-rouge">.com</code>, <code class="language-plaintext highlighter-rouge">.org</code>, <code class="language-plaintext highlighter-rouge">.xyz</code>, or any other “popular” domain.</li>
  <li>You can have it for free for “only” one year, then you will have to renew your subscription.</li>
  <li>You have to pay if you want to see analytics on netlify</li>
</ul>


    </div>
