import { DynamoDBClient } from '@aws-sdk/client-dynamodb'
import {
  DynamoDBDocumentClient,
  GetCommand,
  PutCommand,
  QueryCommand,
  ScanCommand,
} from '@aws-sdk/lib-dynamodb'

const client = new DynamoDBClient({
  region: process.env.AWS_REGION || 'us-west-2',
})

const docClient = DynamoDBDocumentClient.from(client, {
  marshallOptions: {
    removeUndefinedValues: true,
    convertEmptyValues: true,
  },
})

export const dynamoStore = {
  tableName: process.env.JOBS_TABLE_NAME || 'job_postings',

  async getItem(id) {
    const result = await docClient.send(
      new GetCommand({
        TableName: this.tableName,
        Key: { id },
      })
    )
    return result.Item
  },

  async putItem(item) {
    await docClient.send(
      new PutCommand({
        TableName: this.tableName,
        Item: item,
      })
    )
    return item
  },

  async query(params) {
    const result = await docClient.send(
      new QueryCommand({
        TableName: this.tableName,
        ...params,
      })
    )
    return result.Items
  },

  async scanAll() {
    const items = []
    let exclusiveStartKey

    do {
      const result = await docClient.send(
        new ScanCommand({
          TableName: this.tableName,
          ExclusiveStartKey: exclusiveStartKey,
        })
      )
      items.push(...(result.Items || []))
      exclusiveStartKey = result.LastEvaluatedKey
    } while (exclusiveStartKey)

    return items
  },
}

export default dynamoStore
