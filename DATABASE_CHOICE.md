# Database Choice Documentation

## My Choice
**Azure Cosmos DB for NoSQL (Core API)**

## Justification
Azure Cosmos DB for NoSQL is the best choice for this text analyzer application because it natively stores JSON documents, which perfectly matches the structure of our analysis results.
The document model eliminates the need for complex schema definitions or object-relational mapping, allowing us to directly persist our analysis JSON as-is. 
Additionally, Cosmos DB's serverless tier aligns with the serverless architecture of Azure Functions, providing automatic scaling without managing infrastructure.

## Alternatives Considered

**Azure Table Storage:** Rejected because Table Storage is designed for simple key-value lookups, not complex JSON documents. Our analysis results contain nested structures (word counts, metadata, timestamps)
that would require serialization and deserialization, adding unnecessary complexity.

**Azure SQL Database:** Rejected because SQL databases require predefined schemas with tables and columns. Our analysis results have flexible fields that may vary, and using a relational database would force us 
to flatten JSON structures into multiple tables with complex joins, which is inefficient for document-based data.

**Azure Blob Storage:** Rejected because Blob Storage is primarily for unstructured data like files and images, not for queryable data. While we could store JSON files as blobs, there is no built-in query capability or indexing, 
making it difficult to retrieve and filter past analysis results efficiently.

## Cost Considerations

Azure Cosmos DB offers a **serverless pricing model** that is ideal for this student lab. With serverless, you pay only for the Request Units (RUs) consumed by your database operations - specifically, pay-per-request pricing with no minimum charge. 
The free tier provides the first 1000 RU/s and 25 GB of storage at no cost per subscription. For this lab's usage pattern (occasional text analysis requests, low data volume), the costs would be minimal (likely under $1 per month) or completely 
free if staying within free tier limits. Unlike provisioned throughput, serverless mode automatically scales to zero during periods of inactivity, making it perfect for learning and development scenarios where the function isn't called continuously.
