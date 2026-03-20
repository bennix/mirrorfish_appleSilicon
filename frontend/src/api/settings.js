import service from './index'

export const getSettings = () =>
  service.get('/api/settings')

export const testSettings = (payload) =>
  service.post('/api/settings/test', payload)

export const saveSettings = (payload) =>
  service.post('/api/settings', payload)

export const getOllamaModels = () =>
  service.get('/api/settings/ollama-models')
