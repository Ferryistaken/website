---
layout: post
title: "Embedding book highlights onto a vector space"
date: 2023-11-20T09:57:43Z
tags: [ai]
description: Discover how to transform book highlights into a searchable vector space using serverless technology for an innovative, cost-effective reading experience.
toc: true
words: 4831
raw: true
---
<ul><li><a href="#exporting-book-highlights-onto-a-website">Exporting book highlights onto a website</a><ul><li><a href="#getting-the-data">Getting the Data</a></li><li><a href="#formatting-the-data">Formatting the data</a></li><li><a href="#generating-embeddings-from-the-book-highlights">Generating embeddings from the book highlights</a></li><li><a href="#semantic-search">Semantic Search</a></li><li><a href="#interactively-visualizing-vector-embeddings">Interactively visualizing vector embeddings</a></li></ul></li></ul>
<p><img src="/assets/posts/book-highlights/book-highlight-diagram.png" alt="book-highlight-diagram.png"></p>
<p>Inspired by <a href="https://sawyerh.medium.com/building-a-scrappy-semantic-search-for-my-reading-highlights-5bb2bcaf25da">this post</a>, I chose to create my own solution to automatically export my book highlights on <a href="https://books.alessandroferrari.live">a website</a> and map them onto a vector space in order to have features such as semantic search.</p>
<p>The process is all serverless, free, and automated. As a bonus, I also get 3 highlights sent to my inbox every day. And again, my total cost for this whole infrastructure is $0.</p>
<p>Here’s the final result: <a href="https://books.alessandroferrari.live">books.alessandroferrari.live</a></p>
<p>And a live representation of my highlights:</p>
<iframe src="https://books.alessandroferrari.live/plotly-out" width="100%" height="600" style="border:none;"></iframe>
<p>The whole system is structured in such a way that every time the google sheet gets updated, the website reflects it after just a few minutes. The system is open an expandable, and features such as <a href="#email-quotes-to-your-inbox">emailing yourself your own quotes</a> can be implemented trivially.</p>
<h2 id="exporting-book-highlights-onto-a-website">Exporting book highlights onto a website</h2>
<p>There are <a href="https://medium.com/@keisuke_w/how-to-copy-and-paste-kindle-highlights-beyond-the-export-limits-8df9c0119981#:~:text=If%20you%E2%80%99d%20like%20to,It%20starts%20downloading.">plenty of resources</a> that explain how to automatically export highlights taken on platforms such as kindle or iBook as a csv format, so I won’t cover that step of the process. It only takes 5 minutes per book to do it manually anyways, and the process varies drastically depending on which reading app you use, for this reason I haven’t included any book exporting pipeline in my system.</p>
<p>The important part is: <strong>all your highlights should be held in a google sheet formatted like this</strong>:</p>
<p><img src="/assets/posts/book-highlights/book-highlight-csv.png" alt="book-highlight-csv.png"></p>
<p>All I keep is the actual highlight and the isbn. <strong>Anything else is just useless data to move around</strong>. I have been thinking about keeping highlight notes in this csv as well, however I like the idea of the website being pure quotes, with my own thoughts on those quotes being stored somewhere else.</p>
<p>The next step is to somehow put these quotes onto a website. Going from this google sheet to a published website is a 4 step process:</p>
<h1 id="steps">Steps</h1>
<ol>
<li>Getting the data as a csv file
</li>
<li>Break up and format the data in a way that is understandable by jekyll
</li>
<li>Generate embeddings from this data
</li>
<li>Deploy the generated site on a hosting service
</li>
</ol>
<h3 id="getting-the-data">Getting the Data</h3>
<p>I found out recently that you can just curl google sheets documents as csv files with this command:</p>
<pre><code>curl -L &lt;google sheet url&gt; -o sheet.csv
</code></pre>
<p>This completes part 1. The only caveat is that the google sheets needs to be readable by anyone with the link, which isn’t something that I particularly care about as everything on that sheet will already be published onto the website.</p>
<h3 id="formatting-the-data">Formatting the data</h3>
<p>Since <a href="https://alessandroferrari.live/host-a-blog-for-free/">I already use Jekyll for the main section of my website</a> I chose to use jekyll for this section too. It’s simple and I’m somewhat familiar with it, however this same process could be replicated with any SSG (or even a webdev framework).</p>
<p>I have a simple python script that generates the jekyll pages based on the url of the spreadsheet. It also adds the authors, titles, cover images, and publishing dates based on google books API. You can find the script <a href="https://github.com/Ferryistaken/books/blob/master/gethighlights.py">here</a>.</p>
<p>For the script to work, make sure that you google books API key is in the environment variable <code>GOOGLE_API_KEY</code>.</p>
<p>The script will generate markdown files of this format:</p>
<pre><code>---
layout: post
title: &quot;The Sailor Who Fell from Grace with the Sea&quot;
authors: &quot;Yukio Mishima&quot;
publisher: &quot;Vintage&quot;
publishedDate: &quot;1994-05-31&quot;
coverImage: &quot;http://books.google.com/books/content?id=B-eBAAAAIAAJ&amp;printsec=frontcover&amp;img=1&amp;zoom=1&amp;source=gbs_api&quot;
highlights:
  - &quot;While Noboru wandered through private dreams Tsukazaki stood at Fusako’s side, and the heat of his body in the sultry chart room was beginning to oppress her: when the parasol she had leaned against a desk clattered suddenly to the floor, she felt as if she herself, fainting, had fallen.&quot;
  - &quot;He hadn’t been able to explain his ideas of glory and death, or the longing and the melancholy pent up in his chest, or the other dark passions choking in the ocean’s swell.&quot;
  - &quot;He ...&quot;
---
</code></pre>
<p>And this is the <code>post</code> layout that this script uses:</p>
<pre><code>---
layout: default
---

&lt;!DOCTYPE html&gt;
&lt;html&gt;
&lt;head&gt;
    &lt;title&gt;Embedding book highlights onto a vector space&lt;/title&gt;
    &lt;script&gt;
    function copyToClipboard(elementId, element) {
        var url = window.location.href.split('#')[0] + '#' + elementId;
        navigator.clipboard.writeText(url).then(function() {
            element.classList.add(&quot;clicked&quot;);

            setTimeout( function() {
                element.classList.remove(&quot;clicked&quot;);
            }, 100);
        }).catch(function(err) {
            console.error('Could not copy text: ', err);
        });
    }
    &lt;/script&gt;
&lt;/head&gt;
&lt;body&gt;
    &lt;div style='text-align: center;'&gt;
        &lt;img src='' alt='Embedding book highlights onto a vector space' style='max-width: 80%;'&gt;
    &lt;/div&gt;

    &lt;h2 style='text-align: center; font-weight: bold; font-size: 24px;'&gt;Embedding book highlights onto a vector space&lt;/h2&gt;
    &lt;p style='text-align: center;'&gt;&lt;br&gt;&lt;/p&gt;

    &lt;h3 style='text-align: center;'&gt;Highlights&lt;/h3&gt;
    &lt;ul style=&quot;list-style-type: none; text-align: center; padding: 0;&quot;&gt;
        
    &lt;/ul&gt;

    &lt;a href=&quot;/&quot;&gt;Back to Home&lt;/a&gt;
&lt;/body&gt;
&lt;/html&gt;
</code></pre>
<p>Already, this creates a perfectly functioning website in which all of your book highlights will be displayed. I wanted to go a step further:</p>
<h3 id="generating-embeddings-from-the-book-highlights">Generating embeddings from the book highlights</h3>
<p>Now to part 3: generating embeddings for features such as clustering and semantic search.</p>
<p>I have a second script, <code>embeddings.py</code> which takes in the downloaded google sheet and generates embeddings using <a href="https://huggingface.co/sentence-transformers"><code>sentence-transformers</code></a>. The best performing model that I have found is <a href="https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2"><code>all-MiniLM-L6-v2</code></a>, a model that maps sentences and paragraphs to a 384 dimensional dense vector space.</p>
<p>This is the script to generate embeddings:</p>
<pre><code>print(&quot;Loading libraries&quot;)

import pandas as pd
from sentence_transformers import SentenceTransformer
import json
import umap.umap_ as umap
import matplotlib.pyplot as plt
import numpy as np
import requests
import os

def get_book_title(isbn):
    api_key = os.environ.get('GOOGLE_API_KEY')
    url = f&quot;https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}&amp;key={api_key}&quot;
    response = requests.get(url)

    if response.status_code != 200:
        return &quot;Title Not Found&quot;

    data = response.json()
    if &quot;items&quot; in data:
        try:
            title = data[&quot;items&quot;][0][&quot;volumeInfo&quot;][&quot;title&quot;]
            return title
        except (IndexError, KeyError):
            return &quot;Title Not Found&quot;
    else:
        return &quot;Title Not Found&quot;

print(&quot;Loading Model&quot;)

# Load the model
model = SentenceTransformer(&quot;all-MiniLM-L6-v2&quot;)
model.max_seq_length = 256

print(&quot;Loading data&quot;)

# Read the CSV file
df = pd.read_csv('sheet.csv')

# Maintain the original 'index' column
df['original_index'] = df.index

# Group by ISBN and create indices within each group
df['group_index'] = df.groupby('isbn').cumcount()

# Extract sentences (highlights/quotes), ISBNs, and group indices
sentences = df['highlight'].tolist()
isbns = df['isbn'].tolist()
group_indices = df['group_index'].tolist()

print(&quot;Encoding data&quot;)

# Generate embeddings
embeddings = model.encode(sentences, normalize_embeddings=True)

# Convert embeddings to list for JSON compatibility and save to JSON
embeddings_list = embeddings.tolist()
data = {
    &quot;sentences&quot;: sentences, 
    &quot;embeddings&quot;: embeddings_list, 
    &quot;isbns&quot;: isbns, 
    &quot;group_indices&quot;: group_indices
}

print(&quot;Saving embeddings&quot;)

with open(&quot;embeddings.json&quot;, &quot;w&quot;) as file:
    json.dump(data, file)

print(&quot;Generating visualization&quot;)

# Dimensionality reduction using UMAP
umap_embeddings = umap.UMAP(n_neighbors=15, n_components=2, metric='cosine').fit_transform(embeddings)

markers = ['o', 's', '^', 'D', '*', 'x', '+', '&gt;', '&lt;', 'p', 'h', 'H', 'X', 'd']

# Creating a color map and fetching titles for each unique ISBN
unique_isbns = list(set(isbns))
isbn_to_title = {isbn: get_book_title(isbn) for isbn in unique_isbns}
colors = plt.cm.jet(np.linspace(0, 1, len(unique_isbns)))
isbn_to_color = {isbn: color for isbn, color in zip(unique_isbns, colors)}

plt.style.use('https://github.com/dhaitz/matplotlib-stylesheets/raw/master/pitayasmoothie-dark.mplstyle')

# Plotting
plt.figure(figsize=(12,10))
legend_elements = []

for idx, isbn in enumerate(unique_isbns):
    indices = [i for i, x in enumerate(isbns) if x == isbn]
    marker_style = markers[idx % len(markers)]  # Cycle through markers

    # Scatter plot
    scatter = plt.scatter(umap_embeddings[indices, 0], umap_embeddings[indices, 1], s=30, color=isbn_to_color[isbn], marker=marker_style)

    # Calculating centroid of each cluster
    centroid_x = np.mean(umap_embeddings[indices, 0])
    centroid_y = np.mean(umap_embeddings[indices, 1])

    # Annotate with book title at the centroid
    plt.annotate(isbn_to_title[isbn], (centroid_x, centroid_y), fontsize=9, ha='center', va='center', color='white')

    # Create a custom legend entry for each ISBN
    legend_elements.append(plt.Line2D([0], [0], marker=marker_style, color='w', label=isbn_to_title[isbn], markersize=10, markerfacecolor=scatter.get_facecolor()[0], linestyle='None'))

plt.title('Vector Space (UMAP)', fontsize=20)

# Add a legend and adjust its properties
legend = plt.legend(handles=legend_elements, title='', loc='upper right', bbox_to_anchor=(1, 0.9), bbox_transform=plt.gcf().transFigure)
legend.get_frame().set_alpha(0.5)  # Adjust the opacity

plt.grid(False)
plt.axis('off')

# Save the plot as a PNG file
plt.savefig(&quot;umap.png&quot;, dpi=300, bbox_inches='tight')
</code></pre>
<p>This script does two things:</p>
<ol>
<li>Downloads the highlights and generates embeddings from it.
</li>
<li>Visualizes this embeddings through <a href="https://books.alessandroferrari.live/umap.png">UMAP</a>.
</li>
</ol>
<p>This is enough to visualize all the highlights and cluster the books. As can be seen from the UMAP visualization, highlights from the same book cluster together and books on the same topic also cluster together, which is very interesting to see.</p>
<h3 id="semantic-search">Semantic Search</h3>
<p>The second part of this system is the script that takes user inputs and queries the vector space for similar highlights. This is done through the following serverless netilfy function:</p>
<pre><code>const math = require('mathjs');

let pipeline;

(async () =&gt; {
  const transformers = await import('@xenova/transformers');
  pipeline = transformers.pipeline;
})();

exports.handler = async (event) =&gt; {
    // URL of the embeddings JSON file
    const embeddingsUrl = 'https://books.alessandroferrari.live/embeddings.json';

    // Fetch the embeddings data from the URL
    const response = await fetch(embeddingsUrl);
    const data = await response.json();

    const sentences = data.sentences;
    const embeddings = data.embeddings;
    const isbns = data.isbns; // Include the ISBNs
    const indexes = data.group_indices;

    console.log(isbns);
    console.log(indexes);

    // Extract query from event
    const query = event.queryStringParameters.q;

    // Initialize the feature extraction pipeline
    let extractor = await pipeline('feature-extraction', 'Xenova/all-MiniLM-L6-v2');

    // Calculate query embedding
    const queryEmbeddingOutput = await extractor(query, { pooling: 'mean', normalize: true });
    const queryEmbedding = queryEmbeddingOutput[0]; // Extract the embedding

    const arrayQueryEmbedding = Array.from(queryEmbedding.data);

    console.log(arrayQueryEmbedding);
    //console.log(embeddings.every(embedding =&gt; Array.isArray(embedding))); // Should also be true


    // Calculate similarities
    let scores = embeddings.map(embedding =&gt; {
        return math.dot(arrayQueryEmbedding, embedding) / 
               (math.norm(arrayQueryEmbedding) * math.norm(embedding));
    });

    // Find top results
    let indices = scores.map((score, index) =&gt; [score, index]);
    indices.sort((a, b) =&gt; b[0] - a[0]);
    let topResults = indices.slice(0, 5);

    console.log(topResults);

    // Prepare response
    const results = topResults.map(item =&gt; {
        return {
            sentence: sentences[item[1]],
            similarity: item[0],  // Add the similarity score
            isbn: isbns[item[1]], // Include the ISBN
            index: indexes[item[1]]
        };
    });

    return {
        statusCode: 200,
        body: JSON.stringify(results)
    };

};
</code></pre>
<p>It’s important to use the same embedding model, otherwise the query will be mapped differently and won’t be of much use.</p>
<p>Through this function I implemented <strong>semantic search</strong>, meaning that I can search for things such as “Stoicism in financial markets” or “Finding meaning through hard work” and these will be the responses:</p>
<p><img src="/assets/posts/book-highlights/semantic-search-demo1.png" alt="semantic-search-demo1.png">
<img src="/assets/posts/book-highlights/semantic-search-demo2.png" alt="semantic-search-demo2.png"></p>
<h3 id="interactively-visualizing-vector-embeddings">Interactively visualizing vector embeddings</h3>
<p>I however wanted to go a step further: I wanted to see a live representation of my highlights, so I wrote a simple python script that lets me see the vector space of the highlights in an interactive manner. Here is <code>live-embeddings.py</code>:</p>
<pre><code>import json
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import umap.umap_ as umap
import numpy as np
import os
import requests
import textwrap

# Function to fetch book titles using Google Books API
def get_book_title(isbn):
    api_key = os.environ.get('GOOGLE_API_KEY')
    url = f&quot;https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}&amp;key={api_key}&quot;
    response = requests.get(url)

    if response.status_code != 200:
        return &quot;Title Not Found&quot;

    data = response.json()
    if &quot;items&quot; in data:
        try:
            title = data[&quot;items&quot;][0][&quot;volumeInfo&quot;][&quot;title&quot;]
            return title
        except (IndexError, KeyError):
            return &quot;Title Not Found&quot;
    else:
        return &quot;Title Not Found&quot;

# Load data from embeddings.json
with open(&quot;embeddings.json&quot;, &quot;r&quot;) as file:
    data = json.load(file)

embeddings = np.array(data[&quot;embeddings&quot;])
sentences = data[&quot;sentences&quot;]
isbns = data[&quot;isbns&quot;]

# Dimensionality reduction using UMAP
umap_embeddings = umap.UMAP(n_neighbors=15, n_components=2, metric='cosine').fit_transform(embeddings)

# Get unique ISBNs and their corresponding titles
unique_isbns = list(set(isbns))
isbn_to_title = {isbn: get_book_title(isbn) for isbn in unique_isbns}
colors = px.colors.qualitative.Plotly

highlight_ids = {isbn: 0 for isbn in unique_isbns}

# Function to generate URL and update highlight IDs
def generate_url(isbn):
    url = f&quot;https://books.alessandroferrari.live/{isbn}#{highlight_ids[isbn]}&quot;
    highlight_ids[isbn] += 1
    return url

# Generate URLs for each highlight
urls = [generate_url(isbn) for isbn in isbns]

# Wrap text for each highlight and append URL
wrapped_sentences_with_url = [
    '&lt;br&gt;'.join(textwrap.wrap(sentence, width=80)) + f&quot;&lt;br&gt;URL: {url}&quot; 
    for sentence, url in zip(sentences, urls)
]

# Prepare Plotly data
plot_data = pd.DataFrame({
    'x': umap_embeddings[:, 0],
    'y': umap_embeddings[:, 1],
    'text': wrapped_sentences_with_url,
    'isbn': isbns
})

# Create Plotly figure
fig = go.Figure()

for idx, isbn in enumerate(unique_isbns):
    isbn_data = plot_data[plot_data['isbn'] == isbn]
    fig.add_trace(go.Scatter(
        x=isbn_data['x'],
        y=isbn_data['y'],
        mode='markers',
        marker=dict(color=colors[idx % len(colors)], size=10),
        text=isbn_data['text'],  # Include the wrapped text with URL
        hoverinfo='text',       # Only show the text on hover
        name=isbn_to_title[isbn]
    ))

# Update layout
fig.update_layout(
    title='',
    plot_bgcolor='white',
    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
)

# Save the figure as an HTML file
fig.write_html(&quot;plotly-out.html&quot;)
</code></pre>
<p>This simple script generates an html file that can be seen <a href="https://books.alessandroferrari.live/plot">here</a>. From this I can see all my highlights by hovering my mouse over the dots.</p>
<p>As a cherry on top, a netlify build can be triggered every time the google sheet gets updated through a simple Google AppScript and AppScript trigger:</p>
<pre><code>function triggerNetlifyBuild() {
var scriptProperties = PropertiesService.getScriptProperties();
var lastDeployTime = scriptProperties.getProperty('lastDeployTime');
var currentTime = new Date().getTime();

// Check if last deploy was less than 5 minutes ago
if (lastDeployTime !== null &amp;&amp; (currentTime - lastDeployTime) &lt; 5 * 60 * 1000) {
	Logger.log('Deploy skipped to prevent spamming. Less than 5 minutes since last deploy.');
	return;
}

scriptProperties.setProperty('lastDeployTime', currentTime.toString());

// Your Netlify hook URL
var netlifyHookUrl = scriptProperties.getProperty('NETLIFY_BUILD_ID')

UrlFetchApp.fetch(netlifyHookUrl, { method: 'POST' });
Logger.log('Netlify build triggered.');
}
</code></pre>
<p>This script sends a post request to a netlify build hook, and can be triggered every time the script gets edited. I also added a countdown to avoid spam.</p>
<h1 id="email-quotes-to-your-inbox">Email quotes to your inbox</h1>
<p>Since this whole system is very expandable and modular, I implemented another cool feature that I saw in products such as Readwise: getting your own quotes in your inbox for recollection and resurfacing old concepts. I implemented this using Google AppScript, making it again free and serverless.</p>
<p>I have a trigger that runs every day between 6am and 7am which picks 3 random quotes from the sheet and formats them nicely in my inbox. Here are the functions:</p>
<pre><code>function getBookInfoByISBN(isbn) {
	var scriptProperties = PropertiesService.getScriptProperties();
	var API_KEY = scriptProperties.getProperty('BOOK_API');
	var url = 'https://www.googleapis.com/books/v1/volumes?q=isbn:' + isbn + '&amp;key=' + API_KEY + '&amp;country=US';
	var response = UrlFetchApp.fetch(url);
	var json = JSON.parse(response.getContentText());
	
	if (json.totalItems &gt; 0) {
		var book = json.items[0].volumeInfo;
		return { title: book.title, author: book.authors ? book.authors.join(&quot;, &quot;) : &quot;Unknown Author&quot; };
	} else {
		return { title: 'Unknown Title', author: 'Unknown Author' };
	}
}
</code></pre>
<pre><code>function sendRandomQuotesEmail() {
	var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
	var data = sheet.getDataRange().getValues();
	var randomQuotes = getRandomQuotes(data, 3);
	
	var message = '&lt;div style=&quot;font-family: Arial, sans-serif; font-size: 14px;&quot;&gt;';
	
	randomQuotes.forEach(function(quote) {
		// Each quote with highlighted background and citation in standard text
		message += `&lt;p style=&quot;word-wrap: break-word;&quot;&gt;` +
		`&lt;span style=&quot;background-color: rgba(255, 226, 130, 0.5);&quot;&gt;${quote.text}&lt;/span&gt;` +
		`&lt;/p&gt;` +
		`&lt;p style=&quot;font-style: italic; margin-top: 5px;&quot;&gt;—${quote.title} by ${quote.author}&lt;/p&gt;`;
	});
	
	// End of the message
	message += '&lt;/div&gt;';
	
	MailApp.sendEmail({
		to: &quot;&lt;your email&gt;&quot;,
		subject: &quot;Your Daily Book Quotes&quot;,
		htmlBody: message
	});
}
</code></pre>
<pre><code>function getRandomQuotes(data, numberOfQuotes) {
	var quotes = [];
	var usedIndices = [];
	
	while (quotes.length &lt; numberOfQuotes) {
		var randomIndex = Math.floor(Math.random() * data.length);
		if (usedIndices.indexOf(randomIndex) === -1) {
			usedIndices.push(randomIndex);
			var isbn = data[randomIndex][1];
			var bookInfo = getBookInfoByISBN(isbn);
			var quoteText = data[randomIndex][0];
			
			quotes.push({
				text: quoteText,
				title: bookInfo.title,
				author: bookInfo.author
			});
		}
	}
	return quotes;
}
</code></pre>
<p>This way I get a daily email with 3 highlights that looks like this:</p>
<p><img src="/assets/posts/book-highlights/daily-email.png" alt="daily-email.png"></p>
<h1 id="summary">Summary</h1>
<p>Wrapping up, this project is a cost-effective solution for transforming book highlights into an interactive, searchable vector space on my website. The system, entirely serverless and automated, updates in real-time with each addition to a Google Sheet. It also leaves space for plugins and extensions, such as the three daily highlights that land in my inbox.</p>
<p>The core of this project lies in how these highlights are not just static text but dynamic data points in a vector space, enabling semantic search. This integration of technology with literature not only highthens the reading experience but also demonstrates the practical application of machine learning in personal projects.</p>
<p>Although this project is public on the internet, I will probably be the one benefitting from it the most, as I like looking back at my own highlights.</p>
<p>The project is currently live at <a href="https://books.alessandroferrari.live">books.alessandroferrari.live</a>. And the source code for it can be found <a href="https://github.com/Ferryistaken/books">on github</a>.</p>
