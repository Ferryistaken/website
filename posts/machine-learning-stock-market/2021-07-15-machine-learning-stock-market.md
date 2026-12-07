---
layout: post
title: "Using Neural Networks to Predict Stock Prices"
date: 2021-07-15T11:53:13Z
tags: [ai, finance, coding, stocks]
description: My ideals
words: 1040
raw: true
---

<div>
      <ul><li><a href="#---code-my-mirror-github">- 🔨 Code (my mirror): <a href="https://github.com/Ferryistaken/Capstone-mirror">github</a></a></li><li><a href="#---docker-dockerhub">- 🐳 Docker: <a href="https://hub.docker.com/r/u3ebmgske4udqutxkw8rkn/capstone-project">dockerhub</a></a></li><li><a href="#data">Data</a></li><li><a href="#importance-of-data">Importance of data:</a></li></ul>
      <h5 id="---code-my-mirror-github">- 🔨 Code (my mirror): <a href="https://github.com/Ferryistaken/Capstone-mirror">github</a></h5>
<h5 id="---docker-dockerhub">- 🐳 Docker: <a href="https://hub.docker.com/r/u3ebmgske4udqutxkw8rkn/capstone-project">dockerhub</a></h5>

<h1 id="using-machine-learning-to-predict-stock-market-prices">Using machine learning to predict stock market prices</h1>

<p>I recently took part in the Columbia <a href="https://precollege.sps.columbia.edu/highschool/online/courses/3-week/big-data-machine-learning-and-their-real-world-applications">summer course</a>: “Big Data, Machine Learning, and their real world applications”, in which I learned about various machine learning models and how to apply them to analyze data and solve real life problems.</p>

<p>As our final project, me and other 3 people from my course chose to create various machine learning models in order to try and predict the direction and price of stocks on a day-to-day basis. Here’s how it went:</p>

<p><em><strong>Side note:</strong> if you’d just like to test the model without the description and explanation, go here: <a href="/machine-learning-stock-market/#how-to-use-the-model">instructions</a></em></p>

<blockquote>
  <p>First rule of Quantitative Finance:
“Everybody is a genius in a bull market.”</p>
</blockquote>

<h2 id="the-project">The project</h2>

<h3 id="description-aka-copying-the-github-readme">Description (AKA Copying the github README):</h3>

<div align="center">
	<img alt="GitHub Workflow Status" src="https://img.shields.io/github/workflow/status/RB3572/Capstone/lint-project" />
	<img alt="Lines of code" src="https://img.shields.io/tokei/lines/github/RB3572/Capstone" />
	<img alt="GitHub" src="https://img.shields.io/github/license/RB3572/Capstone" />
	<img alt="GitHub repo file count" src="https://img.shields.io/github/directory-file-count/RB3572/Capstone" />
	<img alt="GitHub code size in bytes" src="https://img.shields.io/github/languages/code-size/RB3572/Capstone" />
	<img alt="GitHub repo size" src="https://img.shields.io/github/repo-size/RB3572/Capstone" />
	<img alt="GitHub last commit" src="https://img.shields.io/github/last-commit/RB3572/Capstone" />
	<img alt="GitHub contributors" src="https://img.shields.io/github/contributors/RB3572/Capstone" />
	<img alt="Docker Automated build" src="https://img.shields.io/docker/automated/u3ebmgske4udqutxkw8rkn/capstone-project" />
	<img alt="Docker Pulls" src="https://img.shields.io/docker/pulls/u3ebmgske4udqutxkw8rkn/capstone-project" />
	<img alt="Docker Image Size (latest by date)" src="https://img.shields.io/docker/image-size/u3ebmgske4udqutxkw8rkn/capstone-project" />
</div>

<h4 id="machine-learning-stock-predictions">Machine Learning Stock Predictions</h4>
<p>Rakshit Kaushik, Alessandro Ferrari, Sergio Papa Estefano, Rishi Bhargava</p>

<h5 id="data">Data</h5>
<p>Past stock data will be obtained using the quantmod package. Quantmod stands for quantitative financial modeling framework, and it is used to “specify, build, trade, and analyse quantitative financial trading strategies.”<a href="https://cran.r-project.org/web/packages/quantmod/quantmod.pdf">(cran.r-project.org)</a> Opening, high, low, closing, and the adjusted closing prices of a stock can be obtained using the <code class="language-plaintext highlighter-rouge">getSymbols()</code> function. It provides data for every day from January 3, 2007 to the current date.</p>

<p><a href="https://i.ibb.co/DfHkKGf/ef221867-8547-4e7b-8a9c-8455011de2bb.png"><img src="https://i.ibb.co/DfHkKGf/ef221867-8547-4e7b-8a9c-8455011de2bb.png" alt="AMZN Price Graph" /></a></p>

<h5 id="importance-of-data">Importance of data:</h5>
<ul>
  <li>Stock Market Data(opening prices, closing prices, high/low prices) =&gt; technology: train an AI model using historical data to predict stock prices =&gt; if successful, we can deploy this application as a private option for our group to use when investing =&gt; less helpful (comparing with the next example)</li>
  <li>Stock Market Data(opening prices, closing prices, high/low prices) =&gt; technology: train an AI model using historical data to predict stock prices =&gt; if successful, we can deploy this application as an open source package for individuals to use when investing =&gt; more helpful (community impact)
    <h4 id="benchmark">Benchmark</h4>
    <p>Existing projects include:</p>
  </li>
  <li><a href="https://github.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/blob/main/scripts/R/2021Summer/day_3.R">MCMC Simulation/MCTS</a>
    <ul>
      <li>MCMC randomly calculates paths that stock price could follow</li>
      <li>MCTS uses past data to tune the parameters used in the MCMC simulation
        <ul>
          <li>parameters: mean, standard deviation</li>
        </ul>
      </li>
      <li>Simulated data will accurately describe historical data =&gt; can be used to make predictions</li>
    </ul>
  </li>
  <li><a href="https://github.com/dineshdaultani/StockPredictions">Sentiment Analysis of Newspapers</a>
    <ul>
      <li>Uses past stock data and newspaper articles</li>
      <li>Sentiment of articles analyzed using Natural Language Toolkit package (NLTK)</li>
      <li>Stock prices and sentiment used as explanatory variables for neural network, stock prediction is the response variable</li>
    </ul>
  </li>
  <li><a href="https://github.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/blob/main/scripts/R/2021Summer/day_4.R">Brownian Motion</a>
    <ul>
      <li>Uses the knowledge that plots of simulated particle movement match plots of stock returns (gif credit: <a href="https://github.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/blob/main/docs/big-data-machine-learning/notes/Day3.md">yiqiao-yin</a>)</li>
      <li>Parameters for brownian motion can be tuned using past data to predict future stock trends</li>
    </ul>
  </li>
</ul>

<p><a href="https://raw.githubusercontent.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/main/pics/brownian-motion.gif"><img src="https://raw.githubusercontent.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/main/pics/brownian-motion.gif" alt="Brownian Motion" /></a></p>

<p><a href="https://raw.githubusercontent.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/main/pics/cross-section-stock-returns.gif"><img src="https://raw.githubusercontent.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/main/pics/cross-section-stock-returns.gif" alt="Stock Market Returns" /></a></p>

<h3 id="proposed-modelalgorithm">Proposed Model/Algorithm:</h3>
<p>1) <strong>Linear Regression</strong>: y=⍺+βx+ε | x = time, y = stock price, ⍺ = y intercept, ε = error. Linear regression is used to find a linear relationship between two variables, or in our case, time and stock price. While linear regression can reveal a trend in stock data, it’s not optimal for predicting stocks, as any sudden change in price can cause a user to lose money.</p>

<p><a href="https://raw.githubusercontent.com/yiqiao-yin/Introduction-to-Machine-Learning-Big-Data-and-Application/main/pics/cross-section-stock-returns.gif"><img src="https://i.ibb.co/XjS5Cqp/91cf0ec1-0a0e-4c28-9dff-ad554150d080.png" alt="Linear Regression" /></a></p>

<p>2) <strong>Recurrent Neural Network using stock returns</strong>: RNNs are designed for sequence prediction problems, making them ideal for predicting stock data. The neural network will use stock returns as both the explanatory and response variables. Another option for data would be to use the closing price. A recurrent neural network could learn from past stock prices and attempt to predict the future. But stock price trends vary from year to year, so training an AI to predict next year’s stock closing prices using last year’s closing price data is un-ideal. Stock returns don’t have as much variation and are better suited for making predictions with an RNN.</p>

<p><a href="https://i.ibb.co/fVWkHCZ/aapl-returns.png"><img src="https://i.ibb.co/fVWkHCZ/aapl-returns.png" alt="Price Return AAPL" /></a></p>

<p>3) <strong>Recurrent Neural Network using golden crosses</strong>: A golden cross occurs when the plotted line of a stock’s long term average crosses the line of its short term average. If the short term average starts below the long term average and crosses above it, the pattern is called a golden cross. Otherwise, it’s called a death cross. A golden cross is a signifier of a bull market. Our model attempts to predict the stock price outcome after a golden cross. Instead of stock returns, our explanatory variable is closing price data as well as the difference between short and long term averages. The response variable is closing prices after the golden cross.  When the two lines cross, the difference of their values is 0 which was represented in our data.</p>

<p><a href="https://i.ibb.co/rGDzzCW/Screen-Shot-2021-07-05-at-2-06-25-PM.png"><img src="https://i.ibb.co/rGDzzCW/Screen-Shot-2021-07-05-at-2-06-25-PM.png" alt="Golden Cross" /></a></p>

<p>4) <strong>Recurrent Neural Network using closing prices</strong>: Mentioned above is how stock price data isn’t great for making a accurate predictions with an RNN. To test this theory, we decided to try using closing prices for both explanatory and response variables in our RNN.</p>

<p><a href="https://i.ibb.co/qY0B1kP/aapl-price.png"><img src="https://i.ibb.co/qY0B1kP/aapl-price.png" alt="Real Price Prediction" /></a></p>

<h3 id="how-to-use-the-model">How to use the model</h3>

<p>To run our webapp, simply install a container engine for your operating system (such as <a href="https://www.docker.com/">Docker</a> or <a href="https://podman.io/">Podman</a>), and pull our container by running:</p>

<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code>docker pull u3ebmgske4udqutxkw8rkn/capstone-project
</code></pre></div></div>

<p>If this doesn’t work, just clone this repository, navigate into the ‘Docker’ directory, and run the <code class="language-plaintext highlighter-rouge">create-docker.sh</code> script (only tested on Unix-like operating systems). This will create a docker image called <code class="language-plaintext highlighter-rouge">capstone-project</code>, which can then be used by running:</p>

<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code>docker run <span class="nt">--rm</span> <span class="nt">-p</span> 3838:3838 localhost/capstone-project:latest
</code></pre></div></div>

<p>This will start the shiny server on <code class="language-plaintext highlighter-rouge">http://127.0.0.1:3838</code></p>


    </div>
