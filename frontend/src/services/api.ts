// src/services/api.ts — API call wrappers

import axios from 'axios'
import type { VerifyResponse } from '../types/api'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000,
})

export async function verifyArgument(
  argument: string,
  includeExplanation = true,
  timeoutMs = 15000
): Promise<VerifyResponse> {
  const { data } = await api.post<VerifyResponse>('/verify', {
    argument,
    include_explanation: includeExplanation,
    timeout_ms: timeoutMs,
  })
  return data
}

export async function getExperiments(): Promise<{ experiments: any[] }> {
  const { data } = await api.get('/experiments')
  return data
}

export async function getHealth(): Promise<{
  status: string
  z3_available: boolean
  llm_configured: boolean
}> {
  const { data } = await api.get('/health')
  return data
}

export async function runEvaluation(condition: string = 'ALL', maxExamples: number = 8): Promise<any> {
  const { data } = await api.post(`/evaluate?condition=${condition}&max_examples=${maxExamples}`)
  return data
}
