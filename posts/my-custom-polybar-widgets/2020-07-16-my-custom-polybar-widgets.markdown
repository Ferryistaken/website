---
layout: post
title: "My custom polybar widgets"
date: 2020-07-16T19:43:51Z
tags: [linux, ricing, unix, rust, coding, noshow]
description: Most of the polybar modules that I use on my personal setup are written in perfect, memory safe, fast, Rust. Here is how!
raw: true
---

<div>
      <ul><li><a href="#context">Context:</a></li><li><a href="#what-does-it-take-to-make-a-polybar-module">What does it take to make a Polybar module?</a></li><li><a href="#my-custom-polybar-modules-written-in-rust">My custom polybar modules, written in Rust</a></li><li><a href="#other-modules-which-are-not-written-in-rust-but-still-useful">Other modules which are not written in rust, but still useful</a><ul><li><a href="#hope-you-liked-the-modules-feel-free-to-use-them-they-are-free-software">Hope you liked the modules, feel free to use them, they are <a href="https://en.wikipedia.org/wiki/The_Free_Software_Definition">free software</a>.</a></li></ul></li></ul></li></ul></li></ul></li></ul>
      
<div class="admonition info rounded">
    <p class="admonition-title">Note from the future (Dec 2023)</p>
    <p>
        Looking back, I had way too much time in highschool : )
    </p>
</div>

<p>In order to practice <a href="https://www.rust-lang.org/">Rust</a> development, and to <a href="https://www.reddit.com/r/unixporn/wiki/themeing/dictionary#wiki_rice">rice</a> my <a href="https://imgur.com/gallery/Xp52JgU">desktop</a> to infinity, I decided to write some custom <a href="https://github.com/polybar/polybar">polybar</a> modules in Rust.</p>

<h1 id="context">Context:</h1>
<p>Polybar is one of the most popular(and expandable) status bars for unix desktops. It is often used with a window manager, because desktop environments tend to have their own status bar. <em>See: <a href="https://askubuntu.com/questions/18078/what-is-the-difference-between-a-desktop-environment-and-a-window-manager">difference between WM and DE</a>.</em> <br />
Because it’s so popular you’d think that there are plenty of modules(a module is basically a widget, for example the clock or the current playing song) freely available. Well, you’d be wrong. I managed to find surprisingly few modules on the internet, and I think that it is because making one is super simple. <br />
Here is my current bar(you have to click on it and <strong><em>ZOOM</em></strong> if you want to see anything, having a 21:9 monitor is <em>hard</em> ok): <a href="/assets/posts/my-custom-polybar-widgets/fullBar.webp"><img src="/assets/posts/my-custom-polybar-widgets/fullBar.webp" alt="my bar" /></a></p>

<h1 id="what-does-it-take-to-make-a-polybar-module">What does it take to make a Polybar module?</h1>
<p>Short answer: any program that outputs text to <a href="https://en.wikipedia.org/wiki/Standard_streams#Standard_output_(stdout)">stdout</a>. Or, in simpler terms: any program that would normally output text to the terminal.
Polybar simply takes that text and formats it nicely, then it displays it in your bar. Because of this, you could write a polybar module that is very specific to your configuration. For instance, I have a module which tells me when my kitchen door is open(since I <em>always</em> leave it open). I achieved this with a WIFI enabled MCU. <br />
With a <a href="https://github.com/Ferryistaken/myScripts/blob/master/portaBagno.sh">simple bash script</a> I managed to get this string to pop up in my bar whenever the door is open for more than 1 minute: <br /> <a href="/assets/posts/my-custom-polybar-widgets/doorWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/doorWidget.webp" alt="doorWidget" /></a> <br />
<strong><em>NOTE:</em></strong>
<em>The white lines are an artifact of my screenshotting software, <a href="https://github.com/dreamer/scrot">scrot</a> I don’t actually see them in the bar.</em> <br />
When I close the door it simply goes away. <br />
Another cool one that I wrote uses a <a href="https://github.com/Ferryistaken/myScripts/blob/master/batPrice.py">python script</a> to display the current value of the <a href="https://basicattentiontoken.org/">BAT</a> token, a relatively new cryptocurrency, so that when it will crash, and I’ll lose all my money, I can instantly cry. Here is what this one looks like: <br /> <a href="/assets/posts/my-custom-polybar-widgets/batWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/batWidget.webp" alt="bat price script" /></a> <br />
Although this scripts are extremely useful, a skilled programmer could spot a major flaw in them in a split second: they aren’t written in pure, sacred Rust.</p>

<h1 id="my-custom-polybar-modules-written-in-rust">My custom polybar modules, written in Rust</h1>
<p>Now, here is some eye candy to recover from those cursed, interpreted, slow scripts.</p>
<ol>
  <li><a href="https://github.com/Ferryistaken/mocPolyWidgetRust">mocPolyWidget</a> - Music on Console Polybar Widget <br />
This is a <a href="https://github.com/Ferryistaken/mocPolyWidgetRust/blob/master/src/main.rs">~102LoC</a> program which gives me information about the currently playing song in <a href="https://github.com/jonsafari/mocp">MOC</a>, a terminal-based music player, which I used to use before fully switching to spotify(more on that on a future post). The code isn’t that bad considering that it’s pure String manipulation in rust, which is comparable to having to paint a portrait using a stick and some toothpaste. You can find the installation instructions and more pictures on the <a href="https://github.com/Ferryistaken/mocPolyWidgetRust">github page</a>. <br />
Here is what it looks like: <br />
<a href="/assets/posts/my-custom-polybar-widgets/mocWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/mocWidget.webp" alt="moc widget" /></a> <br />
As you can see it displays some useful info, such as the name of the artist, the name of the track, if it’s playing or not, and it even has a little graphic which tells me where I am in the song <br /></li>
  <li><a href="https://github.com/Ferryistaken/nmPolyWidget">nmPolyWidget</a> - Network Manager Polybar Widget <br />
This is a <a href="https://github.com/Ferryistaken/nmPolyWidget/blob/master/src/main.rs">~140LoC</a> program which tells me the network status(using <a href="https://wiki.archlinux.org/index.php/NetworkManager">NetworkManager</a>), and my internal IP Address. <br />
The <a href="https://github.com/Ferryistaken/nmPolyWidget/blob/master/src/main.rs">code</a> is <em>waaaay</em> cleaner than the other program, I <em>even</em> have a custom IP address struct. <br />
Here is what this one looks like: <br />
<a href="/assets/posts/my-custom-polybar-widgets/nmWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/nmWidget.webp" alt="nm widget" /></a> <br />
Here it’s telling me the name of the WiFi network that I’m connected to (ORBI80), the signal strength, and my internal IP address <br /></li>
</ol>

<h1 id="other-modules-which-are-not-written-in-rust-but-still-useful">Other modules which are not written in rust, but still useful</h1>
<p>I know that I promised you only perfect, memory safe, rust code, but you might want to take a look at this other modules too.</p>
<ol>
  <li>Uptime module <br />
This module tells me for how much time my pc has been on without a restart, which is useful for when I get angry at my pc for using 2 GBs of ram more than usual, but then I find out that it’s been on for 3 days in a row. <br />
Here is what it looks like: <br />
<a href="/assets/posts/my-custom-polybar-widgets/uptimeWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/uptimeWidget.webp" alt="uptime widget" /></a> <br />
Getting this up and running is <em>extremely</em> simple, all you have to do is put this lines of code inside of your polybar config file: <br />
    <div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="o">[</span>module/uptime]
<span class="nb">type</span> <span class="o">=</span> custom/script
<span class="nb">exec</span> <span class="o">=</span> <span class="nb">awk</span> <span class="s1">'{printf("%dd : %02dh : %02dm\n",($1/60/60/24),($1/60/60%24),($1/60%60),($1%60))}'</span> /proc/uptime
format-underline <span class="o">=</span> <span class="k">${</span><span class="nv">colors</span><span class="p">.alert</span><span class="k">}</span>
interval <span class="o">=</span> 60
</code></pre></div>    </div>
    <p>This will update the time every minute, and print it in a fancy format <br /></p>
  </li>
  <li>Current Kernel Version <br />
This is completely useless, and is purely for looks, because <em>even on archlinux</em>, I change kernel version usually once every 2 weeks, but even if it changed daily, knowing your kernel version itself isn’t that useful. <br />
<em>But hey, it looks cool.</em> <br />
<a href="/assets/posts/my-custom-polybar-widgets/kernelWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/kernelWidget.webp" alt="kernel widget" /></a> <br />
To achieve it put this in you config:
    <div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="o">[</span>module/kernel]
<span class="nb">type</span> <span class="o">=</span> custom/script
<span class="nb">exec</span> <span class="o">=</span> <span class="s2">"uname -r"</span>
format-underline <span class="o">=</span> <span class="c">#c47d83</span>
interval <span class="o">=</span> 18000
</code></pre></div>    </div>
  </li>
  <li>Ram used <br />
This displays the memory used in megabytes, out of all the ram on your system, and then also the percentage. <br />
Here it is: <br />
<a href="/assets/posts/my-custom-polybar-widgets/ramWidget.webp"><img src="/assets/posts/my-custom-polybar-widgets/ramWidget.webp" alt="ram widget" /></a> <br />
I don’t even remember writing this, it’s very ugly, please don’t bully me:
    <div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="o">[</span>module/myMemory]
<span class="nb">type</span> <span class="o">=</span> custom/script
<span class="nb">exec</span> <span class="o">=</span> <span class="s2">"vmstat -s | sed -n '2p' | sed 's/[[:space:]]//g' | sed 's/K*//' | sed -E 's/(Kusedmemory)+</span><span class="nv">$/</span><span class="s2">/' | cut -c 1-4"</span>
format-underline <span class="o">=</span> <span class="c">#4bffdc</span>
interval <span class="o">=</span> 2
</code></pre></div>    </div>
  </li>
</ol>

<h5 id="hope-you-liked-the-modules-feel-free-to-use-them-they-are-free-software">Hope you liked the modules, feel free to use them, they are <a href="https://en.wikipedia.org/wiki/The_Free_Software_Definition">free software</a>.</h5>


    </div>
