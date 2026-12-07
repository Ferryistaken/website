---
layout: post
title: "Create a minimize menu in bspwm"
date: 2021-02-21T22:54:59Z
tags: [linux, ricing, os, unix, software, noshow]
description: Writeup to create a way to minimize windows in bspwm
raw: true
---
<ul><li><a href="#introduction">Introduction</a></li><li><a href="#solution-create-your-own-minimize-menu">Solution: create your own minimize menu</a><ul><li><a href="#feature-list">Feature List:</a><ul><li><a href="#how-i-did-it">How I did it</a><ul><li><a href="#polybar-integration">Polybar integration</a></li></ul></li></ul></li></ul></li></ul>
<h1 id="introduction">Introduction</h1>
<p>In this guide I will show you how to create a basic minimize menu in bspwm.</p>
<p>This is my bspwmrc:</p>
<pre><code>#! /bin/sh

#### MONITORS ####

bspc monitor -d 1 2 3 4 5 6 7 8 9 10 11

#### UTILITIES AUTOSTART ####

# keybinds
killall -q sxhkd; sxhkd &amp;

# polybar
if ! [ &quot;$DESKTOP_SESSION&quot; = &quot;plasma-bspwm&quot; ];
then
	bash $HOME/.config/polybar/launchBSPWM.sh &amp;
fi

# picom
if ! [ &quot;$DESKTOP_SESSION&quot; = &quot;plasma-bspwm&quot; ];
then
	killall -q picom; picom --config $HOME/.config/picom/picom.conf &amp;
fi

# music visualizer
if ! [ &quot;$DESKTOP_SESSION&quot; = &quot;plasma-bspwm&quot; ];
then
	killall -q glava; glava --desktop --force-mod=$(shuf -n 1 ~/.config/glava/modes.txt)&amp;
fi


# automatic screen lock
if ! [ &quot;$DESKTOP_SESSION&quot; = &quot;plasma-bspwm&quot; ];
then
	pkill -f &quot;watch -n 120 /home/ferry/Documents/scripts/lockScreenInactive.sh&quot;; watch -n 120 $HOME/Documents/scripts/lockScreenInactive.sh&amp;
fi

# this makes them not steal focus
bspc config ignore_ewmh_focus true

#### COMMANDS ####

bspc config border_width         3
bspc config window_gap           15
bspc config top_padding          0
bspc config pointer_motion_interval 7

bspc config split_ratio          0.5
bspc config borderless_monocle   true
bspc config gapless_monocle      true

# focus on hover
bspc config focus_follows_pointer true


#### Window Rules ####

bspc rule -a Pavucontrol state=floating
bspc rule -a Enpass state=floating
bspc rule -a Alacritty:floatterm state=floating
bspc rule -a Pcmanfm state=floating
bspc rule -a File-roller state=floating

bspc rule -a galculator state=floating

# Desktop 6
bspc rule -a java-lang-Thread desktop=6 focus=off follow=off

# Desktop 8
bspc rule -a Discord desktop=8 focus=off follow=off

# Desktop 9
bspc rule -a Spotify desktop=9 focus=off follow=off

# Desktop 10
bspc rule -a Transmission-gtk desktop=10 focus=off follow=off
bspc rule -a Mailspring follow=off focus=off desktop=10
bspc rule -a Enpass follow=off focus=off desktop=10

# For a floating terminal
bspc rule -a Alacritty:coolEqualizer state=floating
bspc rule -a Alacritty:coolEqualizer --flag sticky=on
bspc rule -a Alacritty:coolEqualizer focus=off


bspc rule -a mplayer2 state=floating
bspc rule -a jetbrains-toolbox state=floating
bspc rule -a Kupfer.py focus=on
bspc rule -a Screenkey manage=off
bspc rule -a Emacs state=tiled


# this is for java applications
wmname LG3D

# source the colors.
. &quot;${HOME}/.cache/wal/colors.sh&quot;

# Set the border colors.
bspc config normal_border_color &quot;$color1&quot;
bspc config active_border_color &quot;$color2&quot;
bspc config focused_border_color &quot;$color15&quot;
bspc config presel_feedback_color &quot;$color1&quot;

#### APP AUTOSTART ####
# mail and return focus
mailspring&amp;
thinkorswim&amp;
enpass&amp;
sleep 10 &amp;&amp; bspc config ignore_ewmh_focus false
</code></pre>
<p>As you can see, other than starting some programs and choosing their desktop, I didn’t change a lot. This is because the best way to customize bspwm is to use its socket architecture, and calling <code>bspc</code> interactively.</p>
<p>The only feature that I missed in bspwm was a way to minimize my windows, as I don’t want to keep an “everything” desktop to throw all my other windows to.</p>
<h1 id="solution-create-your-own-minimize-menu">Solution: create your own minimize menu</h1>
<p>To overcome this problem and to facilitate my workflow, I decided to implement the “Minimize” feature myself, since <code>bspwm</code> already has a “hide window” feature.</p>
<h2 id="feature-list">Feature List:</h2>
<p>This is what features I needed:</p>
<ol>
<li>The minimized windows shouldn’t be shown on the screen (pretty obvious).
</li>
<li>I should be able to choose which window to show again at any time.
</li>
<li>Everything should be cross-desktop, so that if I minimize something in desktop 1, I should be able to maximize it in desktop 6.
</li>
</ol>
<h3 id="how-i-did-it">How I did it</h3>
<p>First of all, I needed a way to minimize (or “hide”) windows. Fortunately bspwm has a simple way to do this: I just enable the <code>hidden</code> flag for the specific window that I wanted to hide. This can be done by running <code>bspc node $1 --flag hidden=on</code> while having a window focused. I also wanted to enable the <code>sticky</code> flag, so that the window would follow me between desktops, and I could maximize it at any time. Since i already used <code>sxhkd</code> for hotkeys, implementing this commands was as easy as creating a new entry in my <code>sxhkdrc</code>.</p>
<pre><code>super + d
	bspc node $1 --flag sticky=on; bspc node $1 --flag hidden=on
</code></pre>
<p>I chose <code>d</code> as the modifier to hide a window because it’s easy to reach and <code>h</code>(for hide) or <code>m</code>(for minimize) were already taken.</p>
<p>The minimize part was done, now I only needed a way to maximize the windows to bring them back.</p>
<p>Finding a way to maximize windows was a bit harder, since I had to find a way to query all hidden windows and choose one to maximize. In order to make it interactive I chose to use <a href="https://github.com/davatorium/rofi">rofi</a> as a menu to choose which window to maximize. Since I wasn’t good enough to self code a bash script to do this, I asked for help on <a href="https://reddit.com/r/bspwm">bspwm’s reddit</a>, and <a href="https://www.reddit.com/user/torreemanuele6">/u/torreemanuele6</a> helped me write <a href="https://github.com/Ferryistaken/myScripts/blob/master/showHidden.sh">this script</a>, which by default uses <code>rofi</code> in <code>dmenu</code> mode, but can be adjusted to use any dmenu clone.</p>
<p>I just added this script as a bind in my <code>sxhkdrc</code> like this:</p>
<pre><code>super + shift + d
	$HOME/.scripts/showHidden.sh
</code></pre>
<p>And now I have a fully functioning minimize/maximize menu in bspwm!</p>
<h4 id="polybar-integration">Polybar integration</h4>
<p>In order to see at all times how many windows I had open I designed a small polybar module, which I called <code>hiddenWindows</code>. This module prints the number of currently hidden windows. Here it is:</p>
<pre><code>[module/hiddenWindows]
type = custom/script
exec = bspc query -N -n .hidden.window | wc -l
;format-prefix = 🔽
format-prefix-foreground = ${colors.color4}
interval = 2
</code></pre>
