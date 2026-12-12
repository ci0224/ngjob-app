import fs from 'node:fs'
import path from 'node:path'

/**
 * Read-only-ish JSON store used for local snapshots and demos.
 * `putItem` also rewrites the JSON file so the store stays consistent.
 */
export function createJsonStore(dataFile) {
  const absolutePath = path.resolve(dataFile)
  const items = JSON.parse(fs.readFileSync(absolutePath, 'utf8'))
  const byId = new Map(items.map((item) => [item.id, item]))

  function persist() {
    const tempPath = `${absolutePath}.tmp`
    fs.writeFileSync(tempPath, JSON.stringify(items, null, 2))
    fs.renameSync(tempPath, absolutePath)
  }

  return {
    tableName: 'job_postings',

    async getItem(id) {
      return byId.get(id)
    },

    async putItem(item) {
      if (item?.id) {
        byId.set(item.id, item)
        const index = items.findIndex((existing) => existing.id === item.id)
        if (index >= 0) items[index] = item
        else items.push(item)
        persist()
      }
      return item
    },

    async query() {
      return []
    },

    async scanAll() {
      return items
    },
  }
}

export default createJsonStore
