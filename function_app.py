# =============================================================================
# IMPORTS - Libraries we need for our function
# =============================================================================
import azure.functions as func  # Azure Functions SDK - required for all Azure Functions
import logging                  # Built-in Python library for printing log messages
import json                     # Built-in Python library for working with JSON data
import re                       # Built-in Python library for Regular Expressions (pattern matching)
import uuid                     # Built-in Python library for generating unique IDs
from datetime import datetime   # Built-in Python library for working with dates and times

# =============================================================================
# CREATE THE FUNCTION APP
# =============================================================================
# This creates our Function App with anonymous access (no authentication required)
# Think of this as the "container" that holds all our functions
app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

# =============================================================================
# DEFINE THE TEXT ANALYZER FUNCTION
# =============================================================================
# The @app.route decorator tells Azure: "When someone visits /api/TextAnalyzer, run this function"
# This is called a "decorator" - it adds extra behavior to our function
@app.route(route="TextAnalyzer")
# including cosmos db output binding to save results to Cosmos DB
@app.cosmos_db_output(
    arg_name="documents",
    database_name="TextAnalyzerDB",           
    container_name="AnalysisResults",         
    create_if_not_exists=True,
    connection="CosmosDbConnectionString" 
)
def TextAnalyzer(req: func.HttpRequest, documents: func.Out[func.Document]) -> func.HttpResponse:
    """
    This function analyzes text and returns statistics about it.
    Results are also saved to Cosmos DB.

    Parameters:
        req: The incoming HTTP request (contains the text to analyze)
        documents: Output binding to Cosmos DB for saving analysis results

    Returns:
        func.HttpResponse: JSON response with analysis results
    """

    # Log a message so we can see in Azure Portal when the function is called
    logging.info('Text Analyzer API was called!')

    # =========================================================================
    # STEP 1: GET THE TEXT INPUT
    # =========================================================================
    # First, try to get 'text' from the URL query string
    # Example URL: /api/TextAnalyzer?text=Hello world
    # req.params.get('text') would return "Hello world"
    text = req.params.get('text')

    # If text wasn't in the URL, try to get it from the request body (JSON)
    if not text:
        try:
            # Try to parse the request body as JSON
            # Example body: {"text": "Hello world"}
            req_body = req.get_json()
            text = req_body.get('text')
        except ValueError:
            # If the body isn't valid JSON, just continue (text stays None)
            pass

    # =========================================================================
    # STEP 2: ANALYZE THE TEXT (if text was provided)
    # =========================================================================
    if text:
        # ----- Word Analysis -----
        # split() breaks the text into a list of words
        # "Hello world" becomes ["Hello", "world"]
        words = text.split()

        # len() counts items in a list
        # ["Hello", "world"] has length 2
        word_count = len(words)

        # ----- Character Analysis -----
        # len() on a string counts characters (including spaces)
        # "Hello world" has 11 characters
        char_count = len(text)

        # replace(" ", "") removes all spaces, then we count
        # "Hello world" becomes "Helloworld" (10 characters)
        char_count_no_spaces = len(text.replace(" ", ""))

        # ----- Sentence Analysis -----
        # re.findall() finds all matches of a pattern
        # r'[.!?]+' means: find any sequence of periods, exclamation marks, or question marks
        # "Hello! How are you?" returns ['!', '?'] (2 sentences)
        # The "or 1" means: if no punctuation found, assume at least 1 sentence
        sentence_count = len(re.findall(r'[.!?]+', text)) or 1

        # ----- Paragraph Analysis -----
        # Paragraphs are separated by blank lines (two newlines: \n\n)
        # split('\n\n') breaks text at blank lines
        # We filter out empty paragraphs with "if p.strip()"
        # strip() removes whitespace - empty strings become "" which is False
        paragraph_count = len([p for p in text.split('\n\n') if p.strip()])

        # ----- Reading Time Calculation -----
        # Average reading speed is about 200 words per minute
        # round(x, 1) rounds to 1 decimal place
        # 100 words / 200 wpm = 0.5 minutes
        reading_time_minutes = round(word_count / 200, 1)

        # ----- Average Word Length -----
        # Total characters (no spaces) divided by number of words
        # We check "if word_count > 0" to avoid dividing by zero
        avg_word_length = round(char_count_no_spaces / word_count, 1) if word_count > 0 else 0

        # ----- Find Longest Word -----
        # max() finds the largest item
        # key=len means "compare words by their length"
        # max(["Hi", "Hello", "Hey"], key=len) returns "Hello"
        longest_word = max(words, key=len) if words else ""

        # =====================================================================
        # STEP 3: BUILD THE RESPONSE
        # =====================================================================
        # Create a Python dictionary with all our analysis results
        # This will be converted to JSON format
        response_data = {
            "analysis": {
                "wordCount": word_count,
                "characterCount": char_count,
                "characterCountNoSpaces": char_count_no_spaces,
                "sentenceCount": sentence_count,
                "paragraphCount": paragraph_count,
                "averageWordLength": avg_word_length,
                "longestWord": longest_word,
                "readingTimeMinutes": reading_time_minutes
            },
            "metadata": {
                # datetime.utcnow() gets current time, isoformat() converts to string
                # Example: "2024-01-15T14:30:00.000000"
                "analyzedAt": datetime.utcnow().isoformat(),

                # Show first 100 characters of text as a preview
                # The syntax: value_if_true if condition else value_if_false
                # This is called a "ternary operator" or "conditional expression"
                "textPreview": text[:100] + "..." if len(text) > 100 else text
            }
        }

        # =====================================================================
        # STEP 4: STORE THE ANALYSIS RESULTS IN COSMOS DB
        # =====================================================================
        # Generate a unique ID for this analysis
        document_id = str(uuid.uuid4())
        
        # Create the document to store in Cosmos DB
        # This includes the analysis results plus original text and ID
        cosmos_document = {
            "id": document_id,  # Required field for Cosmos DB
            "analysis": response_data["analysis"],
            "metadata": response_data["metadata"],
            "originalText": text,
            "analyzedAt": datetime.utcnow().isoformat()
        }
        
        # Save to Cosmos DB using the output binding
        documents.set(func.Document.from_dict(cosmos_document))
        
        # Add the stored record ID to the response so the user knows where to find it
        response_data["storedRecordId"] = document_id

        # Return a successful HTTP response
        # json.dumps() converts Python dictionary to JSON string
        # indent=2 makes the JSON nicely formatted (2 spaces per indent level)
        # mimetype tells the browser "this is JSON data"
        # status_code=200 means "OK - Success"
        return func.HttpResponse(
            json.dumps(response_data, indent=2),
            mimetype="application/json",
            status_code=200
        )

    # =========================================================================
    # STEP 5: HANDLE MISSING TEXT (Error Response)
    # =========================================================================
    else:
        # If no text was provided, return helpful instructions
        instructions = {
            "error": "No text provided",
            "howToUse": {
                "option1": "Add ?text=YourText to the URL",
                "option2": "Send a POST request with JSON body: {\"text\": \"Your text here\"}",
                "example": "https://your-function-url/api/TextAnalyzer?text=Hello world"
            }
        }

        # Return an error response
        # status_code=400 means "Bad Request - client made an error"
        return func.HttpResponse(
            json.dumps(instructions, indent=2),
            mimetype="application/json",
            status_code=400
        )


# =============================================================================
# DEFINE THE GET ANALYSIS HISTORY FUNCTION
# =============================================================================
@app.route(route="GetAnalysisHistory")
@app.cosmos_db_input(
    arg_name="history_docs",
    database_name="TextAnalyzerDB",
    container_name="AnalysisResults",
    sql_query="SELECT * FROM c ORDER BY c._ts DESC",
    connection="CosmosDbConnectionString" 
)
def GetAnalysisHistory(req: func.HttpRequest, history_docs: func.DocumentList) -> func.HttpResponse:
    """
    This function retrieves past text analysis results from Cosmos DB.
    
    Parameters:
        req: The incoming HTTP request (contains optional limit parameter)
        history_docs: Input binding to Cosmos DB that automatically retrieves documents
    
    Returns:
        func.HttpResponse: JSON array of past analysis results
    """
    
    logging.info('Get Analysis History API was called!')
    
    # Get the limit query parameter (default to 10 if not provided)
    limit_str = req.params.get('limit')
    limit = 10  # default value
    
    if limit_str:
        try:
            limit = int(limit_str)
            # Ensure limit is reasonable (max 100 to prevent performance issues)
            if limit > 100:
                limit = 100
        except ValueError:
            # If limit is not a valid integer, use default
            pass
    
    # Convert DocumentList to a list of dictionaries
    results = []
    for doc in history_docs:
        doc_dict = doc.to_dict()
        results.append(doc_dict)
    
    # Apply limit (Cosmos DB query already sorted by timestamp descending)
    limited_results = results[:limit]
    
    # Prepare the response
    response = {
        "count": len(limited_results),
        "limit": limit,
        "results": limited_results
    }
    
    return func.HttpResponse(
        json.dumps(response, indent=2),
        mimetype="application/json",
        status_code=200
    )