export const queries = {
  getJob: async (_, { id }, { store }) => {
    return await store.getItem(id)
  },

  listJobs: async (_, __, { store }) => {
    return await store.scanAll()
  },
}
