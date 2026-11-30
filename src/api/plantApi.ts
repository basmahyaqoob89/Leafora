
import { isAxiosError } from 'axios';
import type { ReportDiagnosis, Specimen } from '../types/plant.types';
import { axiosInstance } from './axiosInstance';
import { endpoints } from './endpoints';

interface ModelPrediction {
  disease: string;
  confidence: number;
  advice?: {
    organic: string[];
    chemical: string[];
    prevention: string[];
  };
  fieldObservations?: string[];
  careRecommendations?: string[];
}

export async function diagnosePlant(
  file: File,
  specimen: Specimen,
): Promise<ReportDiagnosis> {
  const payload = new FormData();
  payload.append('file', file);

  const { data } = await axiosInstance.post<unknown>(
    endpoints.diagnosis,
    payload,
  );

  if (!isModelPrediction(data)) {
    throw new Error('Unexpected diagnosis response');
  }

  // Example: Tomato___Early_blight
  const detectedClass = data.disease;
  const [plantName, condition] = detectedClass.split('___');

  return {
    specimen: {
      name: specimen.name,
      source: specimen.source,
    },
    status: 'complete',
    plantName: plantName?.replaceAll('_', ' '),
    predictedCondition: condition?.replaceAll('_', ' ') ?? detectedClass,
    detectedClass,
    confidence: data.confidence / 100,
    advice: isAdvice(data.advice) ? data.advice : undefined,
    fieldObservations: isStringList(data.fieldObservations) ? data.fieldObservations : [],
    careRecommendations: isStringList(data.careRecommendations) ? data.careRecommendations : [],
  };
}

function isStringList(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(item => typeof item === 'string');
}

function isAdvice(value: unknown): value is NonNullable<ModelPrediction['advice']> {
  if (!value || typeof value !== 'object') return false;
  const data = value as Record<string, unknown>;
  return ['organic', 'chemical', 'prevention'].every(key => isStringList(data[key]));
}

function isModelPrediction(value: unknown): value is ModelPrediction {
  if (!value || typeof value !== 'object') return false;

  const data = value as Record<string, unknown>;

  return typeof data.disease === 'string'
    && typeof data.confidence === 'number'
    && data.confidence >= 0
    && data.confidence <= 100;
}

export function getDiagnosisErrorMessage(error: unknown): string {
  if (!isAxiosError(error)) {
    return 'The inspection returned an unexpected result. Please try again.';
  }

  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return 'The inspection took too long. Please try again.';
  }

  if (!error.response) {
    return 'Could not reach the inspection service. Check your connection and try again.';
  }

  const { status } = error.response;

  if (status >= 500 || status === 429) {
    return 'The inspection service is temporarily unavailable. Please try again later.';
  }

  if ([400, 413, 415, 422].includes(status)) {
    return 'The inspection service could not accept this image. Try a different JPG, PNG, or WebP image.';
  }

  return 'The inspection request could not be completed. Please try again later.';
}
