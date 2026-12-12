import 'dotenv/config'
import { createServer } from 'node:http'
import { existsSync } from 'node:fs'
import { createYoga, createSchema } from 'graphql-yoga'

import { typeDefs } from './src/typeDefs/schema.js'
import { queries } from './src/resolvers/queries.js'

// Prefer an explicit JSON file; otherwise use data/jobs.json if present;
// otherwise fall back to DynamoDB.
const dataFile =
  process.env.JOBS_DATA_FILE ||
  (existsSync('data/jobs.json') ? 'data/jobs.json' : null)

let store
if (dataFile) {
  // Imported lazily so JSON mode does not require the AWS SDK to be installed.
  const { createJsonStore } = await import('./src/config/jobsStore.js')
  store = createJsonStore(dataFile)
} else {
  const { dynamoStore } = await import('./src/config/dynamodb.js')
  store = dynamoStore
}

const schema = createSchema({
  typeDefs,
  resolvers: {
    Query: queries,
  },
})

const yoga = createYoga({
  schema,
  cors: {
    origin: '*',
    methods: ['GET', 'POST', 'OPTIONS'],
    allowedHeaders: ['content-type', 'authorization'],
  },
  context: () => ({ store }),
})

const server = createServer(yoga)
const port = Number(process.env.PORT || 8100)
const host = process.env.HOST || '127.0.0.1'

server.listen(port, host, () => {
  const source = dataFile ? `json: ${dataFile}` : 'dynamodb'
  console.log(`NG Job GraphQL API running on http://${host}:${port}/graphql (${source})`)
})
