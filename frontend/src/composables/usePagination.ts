import { reactive, ref } from 'vue'
import type { PageResult } from '@/api/request'

/**
 * 轻量分页封装：管理 pageNum/pageSize/total + 触发查询，各列表页复用，避免重复分页样板代码。
 */
export function usePagination<T, Q extends Record<string, any>>(
  fetcher: (query: Q & { pageNum: number; pageSize: number }) => Promise<PageResult<T>>,
  extraQuery: () => Q,
) {
  const loading = ref(false)
  const records = ref<T[]>([]) as { value: T[] }
  const page = reactive({ pageNum: 1, pageSize: 10, total: 0 })

  async function fetch() {
    loading.value = true
    try {
      const result = await fetcher({ ...extraQuery(), pageNum: page.pageNum, pageSize: page.pageSize } as Q & {
        pageNum: number
        pageSize: number
      })
      records.value = result.records
      page.total = result.total
    } finally {
      loading.value = false
    }
  }

  function search() {
    page.pageNum = 1
    return fetch()
  }

  return { loading, records, page, fetch, search }
}
