"""
PostgreSQL VM Repository Implementation
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer, Decimal
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime

from domain.entities.virtual_machine import VirtualMachine
from domain.value_objects.vm_id import VMId
from domain.value_objects.vm_status import VMStatus
from domain.value_objects.resource_spec import ResourceSpec
from domain.value_objects.money import Money
from application.ports.repositories import VMRepository
import json

Base = declarative_base()

class VMModel(Base):
    """SQLAlchemy model for VirtualMachine"""
    __tablename__ = 'virtual_machines'
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    provider = Column(String, nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    
    # Resource specification
    cpu_cores = Column(Integer, nullable=False)
    memory_gb = Column(Integer, nullable=False)
    storage_gb = Column(Integer, nullable=False)
    
    # Cost information
    estimated_cost_amount = Column(Decimal(10, 2), nullable=False)
    estimated_cost_currency = Column(String, default='USD')
    actual_cost_amount = Column(Decimal(10, 2), nullable=True)
    actual_cost_currency = Column(String, nullable=True)
    
    # Metadata as JSON
    metadata = Column(Text, nullable=True)

class PostgreSQLVMRepository(VMRepository):
    """PostgreSQL implementation of VM repository"""
    
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Create tables
        Base.metadata.create_all(bind=self.engine)
    
    def save(self, vm: VirtualMachine) -> None:
        """Save VM to PostgreSQL"""
        session = self.SessionLocal()
        try:
            # Convert domain entity to SQLAlchemy model
            vm_model = self._to_model(vm)
            
            # Check if exists
            existing = session.query(VMModel).filter(VMModel.id == vm.id.value).first()
            if existing:
                # Update existing
                for key, value in vm_model.__dict__.items():
                    if not key.startswith('_'):
                        setattr(existing, key, value)
                existing.updated_at = datetime.now()
            else:
                # Create new
                session.add(vm_model)
            
            session.commit()
            self.logger.info(f"VM {vm.id.value} saved to PostgreSQL")
            
        except Exception as e:
            session.rollback()
            self.logger.error(f"Error saving VM {vm.id.value}: {e}")
            raise
        finally:
            session.close()
    
    def find_by_id(self, vm_id: VMId) -> Optional[VirtualMachine]:
        """Find VM by ID"""
        session = self.SessionLocal()
        try:
            vm_model = session.query(VMModel).filter(VMModel.id == vm_id.value).first()
            return self._to_entity(vm_model) if vm_model else None
        finally:
            session.close()
    
    def find_all_by_provider(self, provider: str) -> List[VirtualMachine]:
        """Find all VMs by provider"""
        session = self.SessionLocal()
        try:
            vm_models = session.query(VMModel).filter(VMModel.provider == provider).all()
            return [self._to_entity(model) for model in vm_models]
        finally:
            session.close()
    
    def find_all_by_status(self, status: VMStatus) -> List[VirtualMachine]:
        """Find all VMs by status"""
        session = self.SessionLocal()
        try:
            vm_models = session.query(VMModel).filter(VMModel.status == status.value).all()
            return [self._to_entity(model) for model in vm_models]
        finally:
            session.close()
    
    def find_by_requested_by(self, requested_by: str) -> List[VirtualMachine]:
        """Find VMs by requester (stored in metadata)"""
        session = self.SessionLocal()
        try:
            # This is a simplified query - in production you'd want proper JSON querying
            vm_models = session.query(VMModel).filter(
                VMModel.metadata.contains(f'"requested_by": "{requested_by}"')
            ).all()
            return [self._to_entity(model) for model in vm_models]
        finally:
            session.close()
    
    def exists(self, vm_id: VMId) -> bool:
        """Check if VM exists"""
        session = self.SessionLocal()
        try:
            count = session.query(VMModel).filter(VMModel.id == vm_id.value).count()
            return count > 0
        finally:
            session.close()
    
    def delete(self, vm_id: VMId) -> bool:
        """Delete VM"""
        session = self.SessionLocal()
        try:
            deleted = session.query(VMModel).filter(VMModel.id == vm_id.value).delete()
            session.commit()
            return deleted > 0
        except Exception as e:
            session.rollback()
            self.logger.error(f"Error deleting VM {vm_id.value}: {e}")
            raise
        finally:
            session.close()
    
    def count_by_provider(self, provider: str) -> int:
        """Count VMs by provider"""
        session = self.SessionLocal()
        try:
            return session.query(VMModel).filter(VMModel.provider == provider).count()
        finally:
            session.close()
    
    def find_all_paginated(
        self, 
        page: int, 
        page_size: int, 
        filters: Optional[dict] = None
    ) -> tuple[List[VirtualMachine], int]:
        """Find VMs with pagination"""
        session = self.SessionLocal()
        try:
            query = session.query(VMModel)
            
            # Apply filters
            if filters:
                if 'provider' in filters:
                    query = query.filter(VMModel.provider == filters['provider'])
                if 'status' in filters:
                    query = query.filter(VMModel.status == filters['status'])
            
            # Get total count
            total_count = query.count()
            
            # Apply pagination
            offset = (page - 1) * page_size
            vm_models = query.offset(offset).limit(page_size).all()
            
            vms = [self._to_entity(model) for model in vm_models]
            return vms, total_count
            
        finally:
            session.close()
    
    def _to_model(self, vm: VirtualMachine) -> VMModel:
        """Convert domain entity to SQLAlchemy model"""
        return VMModel(
            id=vm.id.value,
            name=vm.name,
            provider=vm.provider,
            status=vm.status.value,
            created_at=vm.created_at,
            updated_at=vm.updated_at,
            cpu_cores=vm.resource_spec.cpu_cores,
            memory_gb=vm.resource_spec.memory_gb,
            storage_gb=vm.resource_spec.storage_gb,
            estimated_cost_amount=vm.estimated_cost.amount,
            estimated_cost_currency=vm.estimated_cost.currency,
            actual_cost_amount=vm.actual_cost.amount if vm.actual_cost else None,
            actual_cost_currency=vm.actual_cost.currency if vm.actual_cost else None,
            metadata=json.dumps(vm.metadata) if vm.metadata else None
        )
    
    def _to_entity(self, model: VMModel) -> VirtualMachine:
        """Convert SQLAlchemy model to domain entity"""
        from decimal import Decimal
        
        resource_spec = ResourceSpec(
            cpu_cores=model.cpu_cores,
            memory_gb=model.memory_gb,
            storage_gb=model.storage_gb
        )
        
        estimated_cost = Money(
            amount=Decimal(str(model.estimated_cost_amount)),
            currency=model.estimated_cost_currency
        )
        
        actual_cost = None
        if model.actual_cost_amount:
            actual_cost = Money(
                amount=Decimal(str(model.actual_cost_amount)),
                currency=model.actual_cost_currency
            )
        
        metadata = json.loads(model.metadata) if model.metadata else {}
        
        vm = VirtualMachine(
            id=VMId(model.id),
            name=model.name,
            provider=model.provider,
            resource_spec=resource_spec,
            estimated_cost=estimated_cost,
            status=VMStatus(model.status),
            metadata=metadata
        )
        
        # Set private attributes
        vm._created_at = model.created_at
        vm._updated_at = model.updated_at
        vm._actual_cost = actual_cost
        
        return vm