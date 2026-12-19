---
layout: post
title: "Custom GTK(3) Theme for each linux application"
date: 2020-09-15T15:09:13Z
tags: [linux, os, ricing, noshow]
description: Guide on how to change the gtk theme of a certain application under unix/linux(X)
raw: true
---

<div>
      <ul><li><a href="#how-to-set-a-custom-gtk-theme-for-each-application">How to set a custom GTK theme for each application</a><ul><li><a href="#tldr">TL;DR</a></li><li><a href="#practical-example-with-vscodium">Practical Example with <a href="https://vscodium.com/">VSCodium</a></a><ul><li><a href="#now-your-application-should-be-using-the-specified-gtk-theme">Now your application should be using the specified GTK theme</a></li></ul></li></ul></li></ul></li></ul>
      <h1 id="how-to-set-a-custom-gtk-theme-for-each-application">How to set a custom GTK theme for each application</h1>
<h2 id="tldr">TL;DR</h2>
<p><strong>Create a custom desktop entry which launches the program with custom environment variables</strong></p>

<p>The general process is:</p>
<ol>
  <li>Create a custom desktop application entry for the app(or copy the default one under <code class="language-plaintext highlighter-rouge">/usr/share/applications/&lt;application-name&gt;.desktop</code>) under <code class="language-plaintext highlighter-rouge">~/.local/share/applications/</code></li>
  <li>Open the file you just copied/created with your favorite editor (<em>or be a man and open it in vim /s</em>)</li>
  <li>Locate the line where it says <code class="language-plaintext highlighter-rouge">Exec:</code> and then the name of the program.</li>
  <li>Add <code class="language-plaintext highlighter-rouge">env GTK_THEME=&lt;theme name&gt;</code> right after <code class="language-plaintext highlighter-rouge">Exec:</code> and put a space after it. ⚠️ Add the name of the theme, not the path to it. <em>(Don’t ask me how much troubleshooting it took me to find out)</em></li>
  <li>Kill all instances of the program, then relaunch it(with an application launcher, not from the command line)</li>
  <li>The program should have the theme specified in it. If it doesn’t it’s because one of these 3 things:
    <ol>
      <li>You don’t have the theme specified installed</li>
      <li>You misspelled the theme name</li>
      <li>You are launching the <em>binary</em>, not the application entry that we just created</li>
    </ol>
  </li>
</ol>

<h2 id="practical-example-with-vscodium">Practical Example with <a href="https://vscodium.com/">VSCodium</a></h2>

<ol>
  <li>Copy the desktop entry from <code class="language-plaintext highlighter-rouge">/usr/share/applications/vscodium-bin.desktop</code>
    <div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nv">$ </span><span class="nb">cp</span> /usr/share/applications/vscodium-bin.desktop <span class="nv">$HOME</span>/.local/share/applications
</code></pre></div>    </div>
  </li>
  <li>Open the file in vim
    <div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nv">$ </span>vim <span class="nv">$HOME</span>/.local/share/applications/vscodium-bin.desktop
</code></pre></div>    </div>
    <p>➜ It should look something like this:</p>
  </li>
</ol>

<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="o">[</span>Desktop Entry]
<span class="nv">Name</span><span class="o">=</span>VSCodium
<span class="nv">Comment</span><span class="o">=</span>Code Editing. Redefined.
<span class="nv">GenericName</span><span class="o">=</span>Text Editor
<span class="nv">Exec</span><span class="o">=</span>/usr/share/vscodium-bin/bin/codium <span class="nt">--unity-launch</span> %F
<span class="nv">Icon</span><span class="o">=</span>vscodium
<span class="nv">Type</span><span class="o">=</span>Application
<span class="nv">StartupNotify</span><span class="o">=</span><span class="nb">true
</span><span class="nv">StartupWMClass</span><span class="o">=</span>VSCodium
<span class="nv">Categories</span><span class="o">=</span>Utility<span class="p">;</span>Development<span class="p">;</span>IDE<span class="p">;</span>
<span class="nv">MimeType</span><span class="o">=</span>text/plain<span class="p">;</span>inode/directory<span class="p">;</span>
<span class="nv">Actions</span><span class="o">=</span>new-empty-window<span class="p">;</span>
<span class="nv">Keywords</span><span class="o">=</span>vscode<span class="p">;</span>

<span class="o">[</span>Desktop Action new-empty-window]
<span class="nv">Name</span><span class="o">=</span>New Empty Window
<span class="nv">Exec</span><span class="o">=</span>/usr/share/vscodium-bin/bin/codium <span class="nt">--new-window</span> %F
<span class="nv">Icon</span><span class="o">=</span>vscodium
</code></pre></div></div>
<ol>
  <li>Edit what’s after <code class="language-plaintext highlighter-rouge">Exec:</code> to make it look like this:</li>
</ol>

<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="o">[</span>Desktop Entry]
<span class="nv">Name</span><span class="o">=</span>VSCodium
<span class="nv">Comment</span><span class="o">=</span>Code Editing. Redefined.
<span class="nv">GenericName</span><span class="o">=</span>Text Editor
<span class="nv">Exec</span><span class="o">=</span><span class="nb">env </span><span class="nv">GTK_THEME</span><span class="o">=</span>deepin-dark /usr/share/vscodium-bin/bin/codium <span class="nt">--unity-launch</span> %F
<span class="nv">Icon</span><span class="o">=</span>vscodium
<span class="nv">Type</span><span class="o">=</span>Application
<span class="nv">StartupNotify</span><span class="o">=</span><span class="nb">true
</span><span class="nv">StartupWMClass</span><span class="o">=</span>VSCodium
<span class="nv">Categories</span><span class="o">=</span>Utility<span class="p">;</span>Development<span class="p">;</span>IDE<span class="p">;</span>
<span class="nv">MimeType</span><span class="o">=</span>text/plain<span class="p">;</span>inode/directory<span class="p">;</span>
<span class="nv">Actions</span><span class="o">=</span>new-empty-window<span class="p">;</span>
<span class="nv">Keywords</span><span class="o">=</span>vscode<span class="p">;</span>

<span class="o">[</span>Desktop Action new-empty-window]
<span class="nv">Name</span><span class="o">=</span>New Empty Window
<span class="nv">Exec</span><span class="o">=</span><span class="nb">env </span><span class="nv">GTK_THEME</span><span class="o">=</span>deepin-dark /usr/share/vscodium-bin/bin/codium <span class="nt">--new-window</span> %F
<span class="nv">Icon</span><span class="o">=</span>vscodium
</code></pre></div></div>

<ol>
  <li>Kill all instances of that application, then relaunch it</li>
</ol>

<h4 id="now-your-application-should-be-using-the-specified-gtk-theme">Now your application should be using the specified GTK theme</h4>

<p>Before:</p>
<p style="text-align: center;"><a href="/assets/posts/custom-gtk3-theme/before.webp"><img src="/assets/posts/custom-gtk3-theme/before.webp" alt="before image" /></a> <br />
<em>Ugly white border</em></p>
<p>After:</p>
<p style="text-align: center;"><a href="/assets/posts/custom-gtk3-theme/after.webp"><img src="/assets/posts/custom-gtk3-theme/after.webp" alt="after image" /></a> <br />
<em>No more ugly white border, much better cool dark border</em></p>


    </div>
