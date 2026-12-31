from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class OutboundCallRequest:
    lead_id: int
    lead_ref: str
    customer_name: str
    customer_phone: str
    preferred_bhk: str | None
    system_prompt: str


@dataclass(frozen=True)
class OutboundCallResponse:
    provider: str  # "bolna" | "mock"
    provider_call_id: str
    status: str
    is_mock: bool
    raw_response: dict


class VoiceProvider(ABC):
    @abstractmethod
    def start_outbound_call(self, request: OutboundCallRequest) -> OutboundCallResponse:
        raise NotImplementedError
