---
layout: post
title: "My Archlinux-Bspwm setup"
date: 2020-07-19T23:51:55Z
tags: [linux, ricing, unix, os, noshow]
description: This is a description of my current arch linux setup that I've been using everyday for the past 6 months
raw: true
---

<div>
      <ul><li><a href="#my-current-setup">My current setup</a><ul><li><a href="#the-operating-system">The operating system</a></li><li><a href="#the-window-manager">The window manager</a></li><li><a href="#the-bar">The bar</a></li><li><a href="#colorschemes-and-pywal">Colorschemes and Pywal</a><ul><li><a href="#betterdiscord-and-spicetify">Betterdiscord and Spicetify</a></li></ul></li><li><a href="#my-terminal">My Terminal</a><ul><li><a href="#shell">Shell</a></li></ul></li><li><a href="#my-text-editor">My text editor</a></li><li><a href="#my-dotfiles">My dotfiles</a></li></ul></li></ul>
      
<div class="admonition info rounded">
    <p class="admonition-title">Note from the future (Dec 2023)</p>
    <p>
        Looking back, I had way too much time in highschool : )
    </p>
</div>

<p>About a year ago, when I still didn’t even know about the existence of <a href="https://www.rust-lang.org/">Rust</a> (I know, <em>dark times</em>), I was browsing reddit, when I laid my eyes on a comment under a screenshot of an <a href="https://www.openbsd.org/">OpenBSD</a> desktop. <br />
The content of that comment isn’t that important, all I remember is that the commenter was saying that <a href="https://www.lifewire.com/what-does-o-p-stand-for-2483372">OP</a> should post his screenshot on another <a href="https://www.reddit.com/r/help/comments/37shum/what_is_a_subreddit/">subreddit</a>: <a href="https://www.reddit.com/r/unixporn/">r/unixporn</a>. <br />
I was intrigued by the name, so I decided to take a look at it. <strong><em>My life hasn’t been the same since</em></strong>. <br /></p>
<blockquote>
  <p><em>If you have no idea what that sub is about, click on <a href="https://www.reddit.com/r/unixporn/top/?t=all">this link</a>, trust me, you will not regret it.</em>   <br /></p>
</blockquote>

<p><a href="https://reddit.com/r/unixporn">Unixporn</a>, <em>as the name suggests</em>, is a subreddit about the customization, and ricing of *nix operating systems. <em>(Linux, Unix, Bsd, MacOS, and everything <a href="https://en.wikipedia.org/wiki/Unix-like">Unix-like</a>)</em>. <br />
Some of them are <a href="https://www.reddit.com/r/unixporn/comments/hpakeu/awesome_afternoon_in_a_perfect_world/">awesome</a>, <em>pun intended</em>, some of them will burn your eyes, <a href="https://www.reddit.com/r/unixporn/comments/cskb33/oc_i_wrote_a_script_that_periodically_sets_your/"><em>but are different, so they still get 3k+ upvotes</em></a>. <br />
Of course, the customization <a href="https://www.reddit.com/r/unixporn/comments/hgba3b/i3_razer_blade_stealth_highlighting_shortcuts_and/">doesn’t stop on the desktop</a>, and sometimes people share <a href="https://www.reddit.com/r/unixporn/comments/ha9q9q/oc_audio_visualizer_that_pulses_the_background_of/">entirely new tools that they coded themselves</a>. <br /> <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/unixporn.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/unixporn.webp" alt="unixporn" /></a> <br /> <br />
After spending all night watching other people’s rices, I decided to nuke my <em>lame</em> <a href="https://manjaro.org/download/#kde-plasma">Manjaro-KDE</a> setup, and install <em>glorious <strong><a href="https://www.archlinux.org/">ArchLinux</a></strong></em>. I started by installing <a href="https://i3wm.org/">I3WM</a>, like some <em>normie</em>. After about a month of being an <a href="https://www.youtube.com/watch?v=B5r47Q1cn_o">i3 scrub</a>, I decided to switch to <a href="https://github.com/baskerville/bspwm">bspwm</a>, because it’s based on a <a href="https://en.wikipedia.org/wiki/Binary_tree">binary tree</a>(which makes it more rational then i3, which is based on a normal tree), and because the keybinds are completely handled by another program, <a href="https://github.com/baskerville/sxhkd">sxhkd</a>, which I was already using because it’s <em>waaaay</em> better than the default i3 keybinds. <br />
I also made a <a href="https://www.reddit.com/r/unixporn/comments/hrb43z/bspwm_pywal_pywal_apps_that_support_custom_css/">post</a> on unixporn myself, <em>but I didn’t get reddit famous.</em></p>

<h1 id="my-current-setup">My current setup</h1>
<p><a href="/assets/posts/my-archlinux-bspwm-setup/screenshot1.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/screenshot1.webp" alt="screenshot1" /></a></p>

<p><a href="/assets/posts/my-archlinux-bspwm-setup/screenshot2.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/screenshot2.webp" alt="screenshot2" /></a></p>

<p><a href="/assets/posts/my-archlinux-bspwm-setup/screenshot3.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/screenshot3.webp" alt="screenshot3" /></a></p>

<p><a href="/assets/posts/my-archlinux-bspwm-setup/screenshot4.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/screenshot4.webp" alt="screenshot4" /></a>
<br /> <br />
After looking at these pristine screenshots you might be wondering how fun I am at parties, <em>but don’t worry</em>, keep reading and your desktop will soon look just like mine, so you will be able to answer that question by yourself. <br /></p>

<h2 id="the-operating-system">The operating system</h2>
<p>The first thing of is the <a href="https://en.wikipedia.org/wiki/Operating_system">OS</a>, as you could probably tell by those <a href="https://github.com/dylanaraps/neofetch">neofetch</a> screenshots(and by the title), I am using <a href="https://www.archlinux.org/">Arch Linux</a>. I chose this distro because it is a <a href="https://en.wikipedia.org/wiki/Rolling_release">rolling release</a>, and it’s extremely lightweight, without being too hard to setup, <em>I am looking at you <a href="https://duckduckgo.com/?q=gentoo&amp;t=brave&amp;ia=web&amp;iai=r1-0&amp;page=1&amp;adx=sltb&amp;sexp=%7B%22v7exp%22%3A%22a%22%2C%22sltexp%22%3A%22b%22%7D">Gentoo</a></em>. <br />
Of course this tools will work on any unix-like OS.</p>

<h2 id="the-window-manager">The window manager</h2>
<p>I use bspwm, a <a href="https://en.wikipedia.org/wiki/Tiling_window_manager">tiling window manager</a>, which means that I don’t have to drag and resize windows around, they just place themselves in an organized grid. Here is what I mean <em>(sorry for the bad quality, as I said in a <a href="https://alessandroferrari.live/my-custom-polybar-widgets/#context">previous article</a> having a 21:9 3440x1440 monitor is hard)</em>: <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/tilingShowCase.gif"><img src="/assets/posts/my-archlinux-bspwm-setup/tilingShowCase.gif" alt="window manager showcase" /></a> <br /></p>

<p>I use sxhkd to manage keybinds. It works very well and it’s highly configurable. It was created by the same creator of bspwm, <a href="https://github.com/baskerville">baskerville</a>, and he recommends to use it with bspwm. <br /></p>

<h2 id="the-bar">The bar</h2>
<p>I use <a href="https://polybar.github.io/">polybar</a> as my bar, it’s highly configurable and very lightweight. I have a whole <a href="https://https://alessandroferrari.live/my-custom-polybar-widgets/">article</a> on some of my <em>custom</em> polybar widgets. <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/bar1.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/bar1.webp" alt="myBar" /></a>
<a href="/assets/posts/my-archlinux-bspwm-setup/bar2.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/bar2.webp" alt="myBar" /></a>
<br />
This is what my bar looks like right now. I chose to break it in half because it was too big, <em>did I mention that it’s hard to have a big monitor?</em>.</p>

<h2 id="colorschemes-and-pywal">Colorschemes and Pywal</h2>
<p>As you may have noticed from the screenshots, my colorschemes are always based on the colors of my wallpaper. I achieved this by using <a href="https://github.com/dylanaraps/pywal">pywal</a>, a tool written in python to generate colorschemes based on a given image. Pywal changes your <a href="https://wiki.archlinux.org/index.php/X_resources">Xresources</a>, which means that every application that uses Xresources(Like your <a href="https://en.wikipedia.org/wiki/Terminal_emulator">terminal</a>), gets updated automatically. <br />
In order to change the colorscheme of other applications you have to follow the instructions for the particular application in the <a href="https://github.com/dylanaraps/pywal/wiki">pywal wiki</a>. <br />
On top of that people wrote some external tools to convert pywal generated colorschemes to colorschemes that are compatible with apps such as <a href="https://discord.com/new">Discord</a>, and <a href="https://www.spotify.com/us/">Spotify</a>. <br />
In order to turn my desktop into a rice field, I couldn’t stop to generated colorschemes for bspwm, polybar, and every single terminal application, I <em>had to</em> go beyond that. <br /></p>

<h3 id="betterdiscord-and-spicetify">Betterdiscord and Spicetify</h3>
<p>After spending a couple more days restlessly scrolling through r/unixporn I came across this <a href="https://www.reddit.com/r/unixporn/comments/fkoi8q/i3gaps_using_pywal_to_change_discord_spotify/">post</a>. I had finally found the final tools that would make everything on my system color coordinated. And it’s all <em>open source</em>. <br />
I instantly download <a href="https://betterdiscord.net/home/">Betterdiscord</a> and <a href="https://github.com/khanhas/spicetify-cli">Spicetify</a>, which are needed in order to use custom css for Discord and Spotify. I then used <a href="https://github.com/FilipLitwora/pywal-discord">pywal-discord</a> to generate colorschemes for discord, and <a href="https://github.com/Ferryistaken/dots/tree/master/spicetify/Themes/wal">this spicetify theme</a> for spotify. <br />
The setup was tedious and the tools are not very well documented but I finally figured it out, thus making every application that I use on a daily basis use the same colorscheme. <br />
Here is my Spotify: <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/spicetify.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/spicetify.webp" alt="spicetify" /></a>
And here is my Discord: <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/discord.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/discord.webp" alt="discord" /></a>
As you can see they use the same base colors.</p>

<h2 id="my-terminal">My Terminal</h2>
<p>I use <a href="https://github.com/thestinger/termite/">termite</a> as my terminal because it has extremely good <a href="https://en.wikipedia.org/wiki/Unicode">unicode</a> support and it’s very lightweight. I would really like to switch to <a href="https://github.com/alacritty/alacritty">alacritty</a> because it’s written in <strong><em>pure rust</em></strong>, but it doesn’t support unicode nearly as well, and as much as I like Rust, functionality comes before pristine code and memory safe applications. <br />
It also supports tabs and a <a href="https://wiki.archlinux.org/index.php/Termite#Usage">“visual mode”</a>, which are cool features to have. <br /></p>
<h3 id="shell">Shell</h3>
<p>I use <a href="https://www.zsh.org/">ZSh</a> as my shell, because of the awesome plugins, such as <a href="https://github.com/zsh-users/zsh-syntax-highlighting">zsh-syntax-highlighting</a> and <a href="https://github.com/zsh-users/zsh-autosuggestions">autosuggestions</a>. <br />
I also have this: <br /></p>
<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c"># vi mode</span>
bindkey <span class="nt">-v</span>
<span class="nb">export </span><span class="nv">KEYTIMEOUT</span><span class="o">=</span>1

<span class="c"># Use vim keys in tab complete menu:</span>
bindkey <span class="nt">-M</span> menuselect <span class="s1">'h'</span> vi-backward-char
bindkey <span class="nt">-M</span> menuselect <span class="s1">'k'</span> vi-up-line-or-history
bindkey <span class="nt">-M</span> menuselect <span class="s1">'l'</span> vi-forward-char
bindkey <span class="nt">-M</span> menuselect <span class="s1">'j'</span> vi-down-line-or-history
bindkey <span class="nt">-v</span> <span class="s1">'^?'</span> backward-delete-char
</code></pre></div></div>
<p>In my config, to have vim keybinds in my shell too, such as <code class="language-plaintext highlighter-rouge">Shift + i</code> to go to the start of the line, <code class="language-plaintext highlighter-rouge">dd</code> to delete line, etc. <br />
I also put <code class="language-plaintext highlighter-rouge">pfetch</code> and <code class="language-plaintext highlighter-rouge">fortune</code> in my zsh, so that I get cool graphics every time that I launch a new terminal it looks like this: <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/terminal.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/terminal.webp" alt="terminalsetup" /></a> <br /></p>

<h2 id="my-text-editor">My text editor</h2>
<p>As you may have grasped by my obsession to have vim keybinds everywhere that I can, I am a <a href="https://www.vim.org/">Vim</a> user(actually <a href="https://neovim.io/">NeoVim</a>, but they are basically the same thing). Simply because, if you are willing to learn the keybinds, it’s the <strong>best text editor</strong>, without exceptions. I tried <a href="https://www.gnu.org/software/emacs/">Emacs</a>, but it’s too slow and bloated. When I need to edit some text, I don’t want to wait a minute for my text editor to start up. And if I really need to spin up a full IDE, I’ll just start VSCode <br />
I will be making another article only on my NeoVim setup, because it really revolutionized the way that I code. <br />
Here is what it looks like now: <br />
<a href="/assets/posts/my-archlinux-bspwm-setup/vimSetup.webp"><img src="/assets/posts/my-archlinux-bspwm-setup/vimSetup.webp" alt="vimsetup" /></a> <br /></p>

<h2 id="my-dotfiles">My dotfiles</h2>
<p><a href="https://github.com/Ferryistaken/dots">This</a> are my dotfiles, I don’t update them very often, but when I update them it’s because I found something new that needs to be backed up. Feel free to use them, but don’t try to sell them as yours!</p>


    </div>
