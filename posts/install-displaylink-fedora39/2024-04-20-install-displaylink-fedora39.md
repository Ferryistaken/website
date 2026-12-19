---
layout: post
title: "How to install the Displaylink drivers on Fedora 40"
date: 2024-04-20T09:59:13Z
tags: [linux, os, hardware]
words: 149
raw: true
---
<ul><li><a href="#setup">Setup</a></li><li><a href="#building-evdi">Building evdi</a></li><li><a href="#installing-displaylink">Installing displaylink</a></li></ul>
<h1 id="setup">Setup</h1>
<p>First off, make sure to remove previously install <code>displaylink</code> and <code>evdi</code> packages.</p>
<pre><code>sudo dnf remove displaylink 'evdi-*'
</code></pre>
<p>And install tools to build packages from source.</p>
<pre><code>sudo dnf groupinstall 'Development Tools'
</code></pre>
<h1 id="building-evdi">Building evdi</h1>
<p>Now build and install the evdi modules.</p>
<pre><code>git clone https://github.com/DisplayLink/evdi
cd evdi
export CPLUS_INCLUDE_PATH=&quot;/usr/include/python3.12:$CPLUS_INCLUDE_PATH&quot;
make
sudo make install
</code></pre>
<h1 id="installing-displaylink">Installing displaylink</h1>
<p>Now, download the right displaylink RPM version from <a href="https://github.com/displaylink-rpm/displaylink-rpm/releases">the displaylink github</a>.</p>
<p>Both the built and src rpm should work, but this guide is going to use the <code>x86_64</code> version.</p>
<pre><code>sudo dnf install '/path/to/rpm/fedora-40-displaylink-1.14.4-1.github_evdi.x86_64.rpm
</code></pre>
<p>Finally reboot. Now displaylink should work. This guide works for Fedora 38, 39, and possibly any new version, given that you pull the latest evdi version, and download the correct displaylink driver rpm.</p>
