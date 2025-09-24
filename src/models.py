from dataclasses import dataclass
from typing import Optional, List

@dataclass
class Exhibitor:
    name: str
    logo: Optional[str] = None
    stand: Optional[str] = None
    heading: Optional[List[str]] = None
    address: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    description: Optional[str] = None
    detail_url: Optional[str] = None

    def to_dict(self):
        return {
            'Name': self.name,
            'Logo': self.logo or '',
            'Stand': self.stand or '',
            'Heading': ', '.join(self.heading) if self.heading else '',
            'Address': self.address or '',
            'Email': self.email or '',
            'Phone': self.phone or '',
            'Website': self.website or '',
            'Description': self.description or ''
        }