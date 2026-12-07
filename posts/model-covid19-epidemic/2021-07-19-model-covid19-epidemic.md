---
layout: post
title: "Modeling the Covid-19 Pandemic using R and Jupyter"
tags: [data, coding, ai]
date: 2021-07-19T14:54:00Z
usemathjax: true
words: 1923
raw: true
---

<div>
      <ul><li><a href="#---notebook-nbviewer">- 📓 Notebook: <a href="https://nbviewer.jupyter.org/github/Ferryistaken/Covid19-R-Modeling/blob/d4d5054f8b7f1e5f9a82b48ea3911eb0874dc62a/R/r-analysis.ipynb">nbviewer</a></a></li><li><a href="#---code-github">- 🔨 Code: <a href="https://github.com/Ferryistaken/Covid19-R-Modeling/blob/master/R/r-analysis.ipynb">github</a></a></li><li><a href="#the-math-behind-the-model">The Math Behind the Model</a></li><li><a href="#the-code-for-the-model">The Code for the Model</a></li><li><a href="#visualization">Visualization</a></li><li><a href="#the-math-behind-the-model-1">The Math Behind the Model</a></li></ul>
      <h5 id="---notebook-nbviewer">- 📓 Notebook: <a href="https://nbviewer.jupyter.org/github/Ferryistaken/Covid19-R-Modeling/blob/d4d5054f8b7f1e5f9a82b48ea3911eb0874dc62a/R/r-analysis.ipynb">nbviewer</a></h5>
<h5 id="---code-github">- 🔨 Code: <a href="https://github.com/Ferryistaken/Covid19-R-Modeling/blob/master/R/r-analysis.ipynb">github</a></h5>

<h1 id="table-of-contents">Table of contents:</h1>
<ol>
  <li><a href="/model-covid19-epidemic/#data-science-for-epidemic-investigation-and-modeling">Introduction</a></li>
  <li><a href="/model-covid19-epidemic/#tools-used">Tools Used</a>
    <ul>
      <li><a href="/model-covid19-epidemic/#my-setup">My Setup</a></li>
      <li><a href="/model-covid19-epidemic/#the-editor">The editor</a></li>
      <li><a href="/model-covid19-epidemic/#dynamic-graphs-with-dygraph">Dygraph</a></li>
    </ul>
  </li>
  <li><a href="/model-covid19-epidemic/#data">Data</a>
    <ul>
      <li><a href="/model-covid19-epidemic/#data-manipulation">Data Manipulation</a></li>
    </ul>
  </li>
  <li><a href="/model-covid19-epidemic/#analysis">Analysis</a>
    <ul>
      <li><a href="/model-covid19-epidemic/#used-models">Used Models</a>
        <ul>
          <li><a href="/model-covid19-epidemic/#sir-model">SIR Model</a></li>
          <li><a href="/model-covid19-epidemic/#seir-model">SEIR Model</a></li>
        </ul>
      </li>
    </ul>
  </li>
</ol>

<h1 id="data-science-for-epidemic-investigation-and-modeling">Data science for epidemic investigation and modeling</h1>

<p>I recently grew an interest in data science and artificial intelligence, and <em>we are still in a pandemic</em> (although hopefully at the end, fingers crossed for the <a href="https://www.yalemedicine.org/news/5-things-to-know-delta-variant-covid">Delta Variant</a>), so I chose to test out some models to work with data from Covid-19.</p>

<h2 id="tools-used">Tools used</h2>

<p>Here are the tools that I used:</p>

<ul>
  <li><strong>R:</strong> R is a programming language used for statistical computing and graphics. The industry standard in the <a href="https://www.gnu.org/philosophy/floss-and-foss.en.html">FLOSS</a> scene.</li>
  <li><strong>covid19.analytics:</strong> <a href="https://cran.r-project.org/web/packages/covid19.analytics/index.html">This</a> is an R package to pull data from the <a href="https://github.com/CSSEGISandData/COVID-19">John Hopkins Center for System Science and Engineering (CSSE)</a>. This source publishes data with a delay of <strong>just one day</strong>. Although they changed the structure of the data <a href="https://github.com/CSSEGISandData/COVID-19/issues/3464">a few times</a>, it’s very usable and mostly reliable.</li>
  <li><strong>dygraphs:</strong> <a href="https://dygraphs.com/">This</a> is another R package that is worth mentioning if you are doing anything in Jupyter (or even in RStudio). Instead of outputting graphs as images, <strong>it generates html and javascript graphs.</strong></li>
  <li><strong>Jupyterlab:</strong> JupyterLab is a “web-based interactive development environment for Jupyter notebooks, code, and data.”<sup id="fnref:1"><a href="#fn:1" class="footnote" rel="footnote" role="doc-noteref">1</a></sup></li>
</ul>

<h2 id="my-setup">My setup</h2>

<p>By using those tools I can come up with a setup like this:</p>

<h3 id="the-editor">The editor</h3>
<p><a href="/assets/posts/model-covid19-epidemic/jupyterlab-setup.webp"><img src="/assets/posts/model-covid19-epidemic/jupyterlab-setup.webp" alt="Jupyterlab Setup" /></a></p>
<blockquote>
  <p>I generally use the light theme for visibility of the graphs, here I used the dark theme because it looks better in screenshots.</p>
</blockquote>

<h3 id="dynamic-graphs-with-dygraph">Dynamic graphs with <code class="language-plaintext highlighter-rouge">dygraph</code>:</h3>
<p><a href="/assets/posts/model-covid19-epidemic/dygraph-showcase.gif"><img src="/assets/posts/model-covid19-epidemic/dygraph-showcase.gif" alt="Dygraph showcase" /></a></p>
<blockquote>
  <p>Using this library, we can produce graphs that react depending on cursor events.</p>
</blockquote>

<h2 id="data">Data</h2>

<p>The data comes from the Center for Systems Science and Engineering (CSSE) at Johns Hopkins University.</p>

<p>Here’s how the data is structured:
<a href="/assets/posts/model-covid19-epidemic/data-structure.webp"><img src="/assets/posts/model-covid19-epidemic/data-structure.webp" alt="Data" /></a></p>

<p>Each <strong>row</strong> is a <strong>country/province</strong>, while each <strong>column</strong> after column 4 is a <strong>day</strong>. This specific screenshot is taken from the confirmed cases csv file.</p>

<p>We can easily pull this data using the <code class="language-plaintext highlighter-rouge">covid19.analysis</code> package described above.</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1"># reads time series data</span><span class="w">
</span><span class="n">all_confirmed_cases</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">covid19.data</span><span class="p">(</span><span class="s2">"ts-confirmed"</span><span class="p">)</span><span class="w">
</span><span class="n">all_confirmed_deaths</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">covid19.data</span><span class="p">(</span><span class="s2">"ts-deaths"</span><span class="p">)</span><span class="w">
</span><span class="n">all_confirmed_recoveries</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">covid19.data</span><span class="p">(</span><span class="s2">"ts-recovered"</span><span class="p">)</span><span class="w">
</span></code></pre></div></div>

<h3 id="data-manipulation">Data manipulation</h3>

<p>We can easily build a cell to manipulate this data:</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="n">indexList</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="nf">c</span><span class="p">()</span><span class="w">
</span><span class="n">countryList</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="nf">c</span><span class="p">()</span><span class="w">

</span><span class="c1"># Get all rows</span><span class="w">
</span><span class="k">for</span><span class="w"> </span><span class="p">(</span><span class="n">i</span><span class="w"> </span><span class="k">in</span><span class="w"> </span><span class="n">rownames</span><span class="p">(</span><span class="n">all_confirmed_cases</span><span class="p">))</span><span class="w"> </span><span class="p">{</span><span class="w">
    </span><span class="c1"># print(c(i, all_confirmed_cases[i, 2]))</span><span class="w">
    </span><span class="n">indexList</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="nf">c</span><span class="p">(</span><span class="n">indexList</span><span class="p">,</span><span class="w"> </span><span class="n">i</span><span class="p">)</span><span class="w">
    </span><span class="n">countryList</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="nf">c</span><span class="p">(</span><span class="n">countryList</span><span class="p">,</span><span class="w"> </span><span class="n">all_confirmed_cases</span><span class="p">[</span><span class="n">i</span><span class="p">,</span><span class="w"> </span><span class="m">2</span><span class="p">])</span><span class="w">
</span><span class="p">}</span><span class="w">

</span><span class="n">country_index_list</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">as.data.frame</span><span class="p">(</span><span class="n">cbind</span><span class="p">(</span><span class="n">indexList</span><span class="p">,</span><span class="w"> </span><span class="n">countryList</span><span class="p">))</span><span class="w">

</span><span class="n">country_index_list</span><span class="p">[</span><span class="m">154</span><span class="p">,</span><span class="w"> </span><span class="p">]</span><span class="w">

</span><span class="c1"># We can see that Italy is index 154, so we are going to  use that</span><span class="w">
</span><span class="n">italy_index</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="m">154</span><span class="w">
</span></code></pre></div></div>

<p>After this, we’ll just extract the relevant rows.</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="n">it_confirmed_cases</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">all_confirmed_cases</span><span class="p">[</span><span class="n">italy_index</span><span class="p">,</span><span class="w"> </span><span class="p">]</span><span class="w">
</span><span class="n">it_confirmed_deaths</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">all_confirmed_deaths</span><span class="p">[</span><span class="n">italy_index</span><span class="p">,</span><span class="w"> </span><span class="p">]</span><span class="w">
</span><span class="n">it_confirmed_recoveries</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">all_confirmed_recoveries</span><span class="p">[</span><span class="n">italy_index</span><span class="p">,</span><span class="w"> </span><span class="p">]</span><span class="w">

</span><span class="n">print</span><span class="p">(</span><span class="s2">"Cases:"</span><span class="p">)</span><span class="w">
</span><span class="n">View</span><span class="p">(</span><span class="n">it_confirmed_cases</span><span class="p">)</span><span class="w">
</span><span class="n">print</span><span class="p">(</span><span class="s2">"Deaths:"</span><span class="p">)</span><span class="w">
</span><span class="n">View</span><span class="p">(</span><span class="n">it_confirmed_deaths</span><span class="p">)</span><span class="w">
</span><span class="n">print</span><span class="p">(</span><span class="s2">"Recoveries:"</span><span class="p">)</span><span class="w">
</span><span class="n">View</span><span class="p">(</span><span class="n">it_confirmed_recoveries</span><span class="p">)</span><span class="w">

</span><span class="n">firstCaseDate</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="s2">"2020-01-31"</span><span class="w">
</span></code></pre></div></div>

<p>We will also need the day of the first case, and we will use that as Day 0 for our models.</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1"># Find index of first case</span><span class="w">
</span><span class="n">firstInfection</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="m">0</span><span class="w">

</span><span class="k">for</span><span class="w"> </span><span class="p">(</span><span class="n">i</span><span class="w"> </span><span class="k">in</span><span class="w"> </span><span class="m">1</span><span class="o">:</span><span class="n">ncol</span><span class="p">(</span><span class="n">it_confirmed_cases</span><span class="p">))</span><span class="w"> </span><span class="p">{</span><span class="w">
    </span><span class="k">if</span><span class="w"> </span><span class="p">(</span><span class="nf">class</span><span class="p">(</span><span class="n">it_confirmed_cases</span><span class="p">[,</span><span class="w"> </span><span class="n">i</span><span class="p">])</span><span class="w"> </span><span class="o">==</span><span class="w"> </span><span class="s1">'integer'</span><span class="w"> </span><span class="o">&amp;&amp;</span><span class="w"> </span><span class="n">it_confirmed_cases</span><span class="p">[,</span><span class="w"> </span><span class="n">i</span><span class="p">]</span><span class="w"> </span><span class="o">&gt;=</span><span class="w"> </span><span class="m">1</span><span class="p">)</span><span class="w"> </span><span class="p">{</span><span class="w">
        </span><span class="n">print</span><span class="p">(</span><span class="n">paste0</span><span class="p">(</span><span class="s2">"Index of the first infection is: "</span><span class="p">,</span><span class="w"> </span><span class="n">i</span><span class="p">,</span><span class="w"> </span><span class="s2">", Number of infections is: "</span><span class="p">,</span><span class="w"> </span><span class="n">it_confirmed_cases</span><span class="p">[,</span><span class="w"> </span><span class="n">i</span><span class="p">]))</span><span class="w">
        
        </span><span class="n">firstInfection</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">it_confirmed_cases</span><span class="p">[,</span><span class="w"> </span><span class="n">i</span><span class="p">]</span><span class="w">
        
        </span><span class="k">break</span><span class="w">
    </span><span class="p">}</span><span class="w">
</span><span class="p">}</span><span class="w">
</span></code></pre></div></div>

<h2 id="analysis">Analysis</h2>

<p>Let’s proceed to analyse this data.</p>

<p>First let’s define some model-agnostic variables, such as the time frame.</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1"># Days that I'm analyzing</span><span class="w">
</span><span class="n">analysis_days</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="m">365</span><span class="w">

</span><span class="c1"># Date list</span><span class="w">
</span><span class="n">dates</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">seq</span><span class="p">(</span><span class="n">as.Date</span><span class="p">(</span><span class="n">firstCaseDate</span><span class="p">),</span><span class="w"> </span><span class="n">by</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="s2">"days"</span><span class="p">,</span><span class="w"> </span><span class="n">length.out</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">analysis_days</span><span class="p">)</span><span class="w">
</span></code></pre></div></div>

<h3 id="used-models">Used Models</h3>

<h4 id="sir-model">SIR Model</h4>

<p>The <a href="https://www.google.com/search?q=Sir+model+&amp;sxsrf=ALeKk01PRPAIyua2TQjDfzCI2NbxVzoFZg%3A1626715569589&amp;ei=sbX1YLGiI7Cw5NoPweermAQ&amp;oq=Sir+model+&amp;gs_lcp=Cgdnd3Mtd2l6EAMyBAgjECcyBAgjECcyBAgjECcyBQgAEJECMgUIABCLAzIFCAAQiwMyBQgAEIsDMgUIABCLAzIFCAAQiwMyBQgAEIsDOgYIABAWEB46BQgAEIYDOgIIADoHCAAQhwIQFEoECEEYAFDjDFi6EGCXE2gAcAJ4AIABbIgBuQKSAQMzLjGYAQCgAQGqAQdnd3Mtd2l6uAEBwAEB&amp;sclient=gws-wiz&amp;ved=0ahUKEwjxvrPd0-_xAhUwGFkFHcHzCkMQ4dUDCA4&amp;uact=5#wptab=s:H4sIAAAAAAAAAONgVuLSz9U3qDAoTq8wfcRoyi3w8sc9YSmdSWtOXmNU4-IKzsgvd80rySypFJLgYoOy-KR4uJC08exiknRNKU1OLMnMz0vMcc7PS04tKHHLL8otzUlcxKqTnJ9bkFhUkpuaV5KYo5Cbn5KaU6yQmaeQWpCZkpqbmZ-Tn16pkAZRDgClBW2QkQAAAA">SIR</a> is one of the simplest <a href="https://en.wikipedia.org/wiki/Compartmental_models_in_epidemiology">compartmental models</a> used in epidemiology. You can read more about it <a href="https://en.wikipedia.org/wiki/Compartmental_models_in_epidemiology#The_SIR_model">here</a>, but simply put, the SIR model divides the population in 3 categories:</p>

<ul>
  <li><strong>S</strong>usceptible</li>
  <li><strong>I</strong>nfected</li>
  <li><strong>R</strong>ecovered (or dead)</li>
  <li><strong>N</strong> = the whole population, \(S + I + R\)</li>
</ul>

<p><a href="https://covid19.uclaml.org/figures/sir_illu.webp"><img src="https://covid19.uclaml.org/figures/sir_illu.webp" alt="SIR Model Graph" /></a></p>

<h5 id="the-math-behind-the-model">The Math Behind the Model</h5>

<p><br /></p>

\[\begin{eqnarray}
	\frac{dS}{dt} &amp; = &amp; - \frac{\beta S I}{N} \\
	\frac{dI}{dt} &amp; = &amp; \frac{\beta S I}{N} - \gamma I \\
	\frac{dR}{dt} &amp; = &amp; \gamma I \\
\end{eqnarray}\]

<p><br /></p>

<p>It can be described by these 3 differential equations, which will show the relations between the Susceptible \(S(t)\), Infected \(I(t)\) and Recovered \(R(t)\) as functions of time.</p>

<p>There are also two parameters, \(\beta\) and \(\gamma\), where beta is the <strong>effective transmission rate</strong>, and gamma is the <strong>effective recovery rate</strong>. We can use these two parameters to obtain \(R_0\), which some of you may have heard if you followed the news.</p>

\[R_0 = \frac{\beta}{\gamma}\]

<h5 id="the-code-for-the-model">The Code for the Model</h5>

<p>Now that we know the math behind the model, we can code it in R.</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="n">susceptible</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="m">60e+06</span><span class="w"> </span><span class="c1"># Source: https://www.statista.com/statistics/786485/population-by-gender-in-italy/#:~:text=Population%20in%20Italy%20in%202020%2C%20by%20gender&amp;text=As%20of%20January%202020%2C%2060.2,roughly%2016%20million%20people%20lived.</span><span class="w">
</span><span class="n">infected</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">firstInfection</span><span class="w">
</span><span class="n">recovered</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="m">0</span><span class="w">

</span><span class="n">initial_state_values</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="nf">c</span><span class="p">(</span><span class="n">S</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">susceptible</span><span class="p">,</span><span class="w"> </span><span class="n">I</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">infected</span><span class="p">,</span><span class="w"> </span><span class="n">R</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">recovered</span><span class="p">)</span><span class="w">

</span><span class="c1"># Parameters</span><span class="w">
</span><span class="c1"># The beta for covid is estimated to be ranging from 1.5 to 6.68. With median of 2.79. Source: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7751056/#:~:text=R0%20of%20COVID%2D19,-R0%20of&amp;text=compared%2012%20studies%20published%20from,an%20interquartile%20range%20of%201.16.</span><span class="w">
</span><span class="c1"># We can simulate this scenario by having our beta as 0.27 and our gamma as 0.1 </span><span class="w">
</span><span class="n">parameters</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="nf">c</span><span class="p">(</span><span class="n">gamma</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="m">0.1</span><span class="p">,</span><span class="w"> </span><span class="n">beta</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="m">0.27</span><span class="p">)</span><span class="w">

</span><span class="c1"># Time points</span><span class="w">
</span><span class="n">time</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">seq</span><span class="p">(</span><span class="n">from</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="m">1</span><span class="p">,</span><span class="n">to</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">analysis_days</span><span class="p">,</span><span class="w"> </span><span class="n">by</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="m">1</span><span class="p">)</span><span class="w">

</span><span class="c1"># SIR model function </span><span class="w">
</span><span class="n">sir_model</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="k">function</span><span class="p">(</span><span class="n">time</span><span class="p">,</span><span class="n">state</span><span class="p">,</span><span class="n">parameters</span><span class="p">){</span><span class="w">
  </span><span class="n">with</span><span class="p">(</span><span class="n">as.list</span><span class="p">(</span><span class="nf">c</span><span class="p">(</span><span class="n">state</span><span class="p">,</span><span class="n">parameters</span><span class="p">)),{</span><span class="w">
    </span><span class="n">N</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">S</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="n">I</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="n">R</span><span class="w">
    </span><span class="n">lambda</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">beta</span><span class="o">*</span><span class="p">(</span><span class="n">I</span><span class="o">/</span><span class="n">N</span><span class="p">)</span><span class="w"> 
    </span><span class="n">dS</span><span class="w"> </span><span class="o">=-</span><span class="w"> </span><span class="n">lambda</span><span class="o">*</span><span class="n">S</span><span class="w">
    </span><span class="n">dI</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">lambda</span><span class="o">*</span><span class="n">S</span><span class="w"> </span><span class="o">-</span><span class="w"> </span><span class="n">gamma</span><span class="o">*</span><span class="n">I</span><span class="w">
    </span><span class="n">dR</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">gamma</span><span class="o">*</span><span class="n">I</span><span class="w">
    
    </span><span class="nf">return</span><span class="p">(</span><span class="nf">list</span><span class="p">(</span><span class="nf">c</span><span class="p">(</span><span class="n">dS</span><span class="p">,</span><span class="n">dI</span><span class="p">,</span><span class="n">dR</span><span class="p">)))</span><span class="w">
  </span><span class="p">}</span><span class="w">
  </span><span class="p">)</span><span class="w">
</span><span class="p">}</span><span class="w">

</span><span class="c1">#Solving the differential equations</span><span class="w">
</span><span class="n">output</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">as.data.frame</span><span class="p">(</span><span class="n">ode</span><span class="p">(</span><span class="n">y</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">initial_state_values</span><span class="p">,</span><span class="w"> </span><span class="n">func</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">sir_model</span><span class="p">,</span><span class="w"> </span><span class="n">parms</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">parameters</span><span class="p">,</span><span class="w"> </span><span class="n">times</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">time</span><span class="p">))</span><span class="w">

</span><span class="n">out_long</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">melt</span><span class="p">(</span><span class="n">output</span><span class="w"> </span><span class="p">,</span><span class="w"> </span><span class="n">id</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="s2">"time"</span><span class="p">)</span><span class="w">

</span><span class="n">colnames</span><span class="p">(</span><span class="n">out_long</span><span class="p">)</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="nf">c</span><span class="p">(</span><span class="s2">"Time"</span><span class="p">,</span><span class="w"> </span><span class="s2">"Variable"</span><span class="p">,</span><span class="w"> </span><span class="s2">"Value"</span><span class="p">)</span><span class="w">
</span></code></pre></div></div>

<h5 id="visualization">Visualization</h5>

<p>And let’s graph the model’s output.</p>

<div class="language-r highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="n">Susceptible</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">out_long</span><span class="p">[</span><span class="m">1</span><span class="o">:</span><span class="n">analysis_days</span><span class="p">,</span><span class="w"> </span><span class="m">3</span><span class="p">]</span><span class="w">
</span><span class="n">Infected</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">out_long</span><span class="p">[(</span><span class="n">analysis_days</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="m">1</span><span class="p">)</span><span class="o">:</span><span class="p">(</span><span class="n">analysis_days</span><span class="o">*</span><span class="m">2</span><span class="p">),</span><span class="w"> </span><span class="m">3</span><span class="p">]</span><span class="w">
</span><span class="n">Recovered</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">out_long</span><span class="p">[(</span><span class="n">analysis_days</span><span class="o">*</span><span class="m">2</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="m">1</span><span class="p">)</span><span class="o">:</span><span class="p">(</span><span class="n">analysis_days</span><span class="o">*</span><span class="m">3</span><span class="p">),</span><span class="w"> </span><span class="m">3</span><span class="p">]</span><span class="w">

</span><span class="n">plot_data</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">as.data.frame</span><span class="p">(</span><span class="n">cbind</span><span class="p">(</span><span class="n">Susceptible</span><span class="o">/</span><span class="m">1000000</span><span class="p">,</span><span class="w"> </span><span class="n">Infected</span><span class="o">/</span><span class="m">1000000</span><span class="p">,</span><span class="w"> </span><span class="n">Recovered</span><span class="o">/</span><span class="m">1000000</span><span class="p">))</span><span class="w">
</span><span class="n">colnames</span><span class="p">(</span><span class="n">plot_data</span><span class="p">)</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="nf">c</span><span class="p">(</span><span class="s2">"Susceptbile"</span><span class="p">,</span><span class="w"> </span><span class="s2">"Infected"</span><span class="p">,</span><span class="w"> </span><span class="s2">"Recovered"</span><span class="p">)</span><span class="w">
</span><span class="n">rownames</span><span class="p">(</span><span class="n">plot_data</span><span class="p">)</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">dates</span><span class="w">

</span><span class="n">plot_data</span><span class="w"> </span><span class="o">&lt;-</span><span class="w"> </span><span class="n">as.xts</span><span class="p">(</span><span class="n">plot_data</span><span class="p">)</span><span class="w">

</span><span class="c1"># head(plot_data)</span><span class="w">

</span><span class="n">dygraph</span><span class="p">(</span><span class="n">plot_data</span><span class="p">)</span><span class="w"> </span><span class="o">%&gt;%</span><span class="w">
    </span><span class="n">dyAxis</span><span class="p">(</span><span class="s2">"y"</span><span class="p">,</span><span class="w"> </span><span class="n">label</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="s2">"People (Millions)"</span><span class="p">)</span><span class="w"> </span><span class="o">%&gt;%</span><span class="w">
    </span><span class="n">dyAxis</span><span class="p">(</span><span class="s2">"x"</span><span class="p">,</span><span class="w"> </span><span class="n">label</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="s2">"Date"</span><span class="p">)</span><span class="w">
</span></code></pre></div></div>

<h4 id="seir-model">SEIR Model</h4>

<p>The <a href="">SEIR</a> model is an expansion on the SIR model. The E stands for <strong>Exposed.</strong> An exposed person is a person that was exposed to the virus, but isn’t <strong>Infectious</strong> yet.</p>

<ul>
  <li><strong>E</strong>xposed: someone who was infected but can’t spread the virus <em>yet</em>.</li>
  <li><strong>N</strong> = total population. This time \(N = S + E + I + R\).</li>
</ul>

<p><a href="https://covid19.uclaml.org/figures/seir_illu.webp"><img src="https://covid19.uclaml.org/figures/seir_illu.webp" alt="SIR Model Graph" /></a></p>

<h5 id="the-math-behind-the-model-1">The Math Behind the Model</h5>

\[\begin{eqnarray}
	\frac{dS}{dt} &amp; = &amp; - \frac{\beta S I}{N} \\
	\frac{dE}{dt} &amp; = &amp; \frac{\beta S i }{N} - \delta E \\
	\frac{dI}{dt} &amp; = &amp; \delta E - \gamma I \\
	\frac{dR}{dt} &amp; = &amp; \gamma I \\
\end{eqnarray}\]

<hr />

<div class="footnotes" role="doc-endnotes">
  <ol>
    <li id="fn:1">
      <p>From their website: <a href="https://jupyter.org/">jupyter.org</a> <a href="#fnref:1" class="reversefootnote" role="doc-backlink">&#8617;</a></p>
    </li>
  </ol>
</div>

    </div>
