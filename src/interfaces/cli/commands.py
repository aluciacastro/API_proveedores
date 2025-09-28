"""
CLI Commands Interface
"""

import click
import json
import sys
from typing import Dict, Any
from tabulate import tabulate
from datetime import datetime

from infrastructure.config.dependency_injection import DIContainer
from infrastructure.config.settings import Settings
from interfaces.facade.multicloud_facade import MultiCloudFacade
from domain.exceptions.domain_exceptions import ValidationError, VMNotFoundException

@click.group()
@click.option('--config', help='Path to configuration file')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.pass_context
def cli(ctx, config, verbose):
    """Multi-Cloud VM Provisioning CLI"""
    ctx.ensure_object(dict)
    
    # Setup configuration
    settings = Settings()
    if verbose:
        settings.logging.level = "DEBUG"
    
    # Setup container and facade
    container = DIContainer(settings)
    facade = MultiCloudFacade(container)
    
    ctx.obj['facade'] = facade
    ctx.obj['container'] = container
    ctx.obj['verbose'] = verbose

@cli.group()
def vm():
    """VM management commands"""
    pass

@vm.command()
@click.argument('provider')
@click.option('--instance-type', '-t', required=True, help='Instance type')
@click.option('--region', '-r', default='us-east-1', help='Region')
@click.option('--cpu-cores', '-c', type=int, default=2, help='CPU cores')
@click.option('--memory-gb', '-m', type=int, default=4, help='Memory in GB')
@click.option('--storage-gb', '-s', type=int, default=50, help='Storage in GB')
@click.option('--requested-by', default='cli-user', help='User requesting the VM')
@click.option('--name', help='VM name')
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def provision(ctx, provider, instance_type, region, cpu_cores, memory_gb, storage_gb, requested_by, name, output):
    """Provision a new VM"""
    facade = ctx.obj['facade']
    
    try:
        click.echo(f"🚀 Provisioning {instance_type} VM in {provider}...")
        
        # Use builder pattern for complex configuration
        from infrastructure.patterns.builders import VMConfigurationBuilder
        
        builder = VMConfigurationBuilder()
        request = (builder
                  .reset()
                  .set_provider(provider)
                  .set_instance_type(instance_type)
                  .set_region(region)
                  .set_resources(cpu_cores, memory_gb, storage_gb)
                  .set_requested_by(requested_by)
                  .add_tag('created_by', 'cli')
                  .add_tag('created_at', datetime.now().isoformat()))
        
        if name:
            request = request.set_vm_name(name)
        
        # Provider-specific configuration
        if provider.lower() == 'aws':
            request = request.with_aws_config('ami-12345678', 'vpc-default')
        elif provider.lower() == 'azure':
            request = request.with_azure_config('rg-default', 'Ubuntu-20.04', 'vnet-default')
        elif provider.lower() in ['gcp', 'google']:
            request = request.with_gcp_config('default-project', 'ubuntu-2004-lts')
        
        # Build and execute
        provision_request = request.build()
        use_case = ctx.obj['container'].get('provision_vm_use_case')
        response = use_case.execute(provision_request)
        
        if output == 'json':
            click.echo(json.dumps({
                'vm_id': response.vm_id,
                'status': response.status,
                'provider': response.provider,
                'estimated_cost': float(response.estimated_cost),
                'region': response.region,
                'instance_type': response.instance_type
            }, indent=2))
        else:
            data = [
                ['VM ID', response.vm_id],
                ['Status', response.status],
                ['Provider', response.provider],
                ['Instance Type', response.instance_type],
                ['Region', response.region],
                ['Estimated Cost', f"${response.estimated_cost}"],
                ['Provider VM ID', response.provider_vm_id or 'N/A']
            ]
            click.echo(tabulate(data, headers=['Property', 'Value'], tablefmt='grid'))
        
        click.echo(f"✅ VM {response.vm_id} provisioned successfully!")
        
    except ValidationError as e:
        click.echo(f"❌ Validation Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@vm.command()
@click.argument('vm_id')
@click.option('--include-metadata', is_flag=True, help='Include metadata in output')
@click.option('--include-cost', is_flag=True, help='Include cost details')
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def status(ctx, vm_id, include_metadata, include_cost, output):
    """Get VM status"""
    try:
        from application.dtos.provision_request import GetVMStatusRequest
        
        request = GetVMStatusRequest(
            vm_id=vm_id,
            include_metadata=include_metadata,
            include_cost_details=include_cost
        )
        
        use_case = ctx.obj['container'].get('get_vm_status_use_case')
        response = use_case.execute(request)
        
        if output == 'json':
            data = {
                'vm_id': response.vm_id,
                'name': response.name,
                'status': response.status,
                'provider': response.provider,
                'created_at': response.created_at.isoformat(),
                'updated_at': response.updated_at.isoformat(),
                'resource_spec': response.resource_spec,
                'estimated_cost': float(response.estimated_cost) if response.estimated_cost else None
            }
            
            if include_metadata and response.metadata:
                data['metadata'] = response.metadata
            
            if include_cost and response.cost_details:
                data['cost_details'] = response.cost_details
            
            click.echo(json.dumps(data, indent=2))
        else:
            data = [
                ['VM ID', response.vm_id],
                ['Name', response.name],
                ['Status', response.status],
                ['Provider', response.provider],
                ['Created', response.created_at.strftime('%Y-%m-%d %H:%M:%S')],
                ['Updated', response.updated_at.strftime('%Y-%m-%d %H:%M:%S')],
                ['CPU Cores', response.resource_spec['cpu_cores']],
                ['Memory (GB)', response.resource_spec['memory_gb']],
                ['Storage (GB)', response.resource_spec['storage_gb']],
                ['Estimated Cost', f"${response.estimated_cost}" if response.estimated_cost else 'N/A']
            ]
            
            click.echo(tabulate(data, headers=['Property', 'Value'], tablefmt='grid'))
            
            if include_metadata and response.metadata:
                click.echo("\n📋 Metadata:")
                metadata_data = [[k, v] for k, v in response.metadata.items()]
                click.echo(tabulate(metadata_data, headers=['Key', 'Value'], tablefmt='simple'))
            
            if include_cost and response.cost_details:
                click.echo("\n💰 Cost Details:")
                cost_data = [[k, v] for k, v in response.cost_details.items()]
                click.echo(tabulate(cost_data, headers=['Metric', 'Value'], tablefmt='simple'))
        
    except VMNotFoundException as e:
        click.echo(f"❌ VM not found: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@vm.command()
@click.argument('vm_id')
@click.option('--reason', default='Terminated via CLI', help='Termination reason')
@click.option('--force', is_flag=True, help='Force termination')
@click.option('--requested-by', default='cli-user', help='User requesting termination')
@click.confirmation_option(prompt='Are you sure you want to terminate this VM?')
@click.pass_context
def terminate(ctx, vm_id, reason, force, requested_by):
    """Terminate a VM"""
    try:
        from application.dtos.provision_request import TerminateVMRequest
        
        request = TerminateVMRequest(
            vm_id=vm_id,
            requested_by=requested_by,
            reason=reason,
            force=force
        )
        
        use_case = ctx.obj['container'].get('terminate_vm_use_case')
        response = use_case.execute(request)
        
        click.echo(f"✅ VM {vm_id} terminated successfully")
        click.echo(f"Final status: {response.status}")
        if response.final_cost:
            click.echo(f"Final cost: ${response.final_cost}")
        
    except VMNotFoundException as e:
        click.echo(f"❌ VM not found: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@vm.command()
@click.option('--provider', help='Filter by provider')
@click.option('--status', help='Filter by status')
@click.option('--user', help='Filter by user')
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def list(ctx, provider, status, user, output):
    """List VMs"""
    try:
        repository = ctx.obj['container'].get('vm_repository')
        
        # Apply filters
        filters = {}
        if provider:
            filters['provider'] = provider
        if status:
            filters['status'] = status.upper()
        if user:
            filters['requested_by'] = user
        
        vms, total = repository.find_all_paginated(1, 100, filters)
        
        if output == 'json':
            vm_data = []
            for vm in vms:
                vm_data.append({
                    'vm_id': vm.id.value,
                    'name': vm.name,
                    'status': vm.status.value,
                    'provider': vm.provider,
                    'created_at': vm.created_at.isoformat(),
                    'estimated_cost': float(vm.estimated_cost.amount)
                })
            
            click.echo(json.dumps({
                'vms': vm_data,
                'total': total,
                'count': len(vms)
            }, indent=2))
        else:
            if not vms:
                click.echo("No VMs found matching the criteria.")
                return
            
            table_data = []
            for vm in vms:
                table_data.append([
                    vm.id.value[:12] + '...',  # Truncate ID
                    vm.name,
                    vm.status.value,
                    vm.provider,
                    vm.created_at.strftime('%Y-%m-%d %H:%M'),
                    f"${vm.estimated_cost.amount}"
                ])
            
            headers = ['VM ID', 'Name', 'Status', 'Provider', 'Created', 'Cost']
            click.echo(tabulate(table_data, headers=headers, tablefmt='grid'))
            click.echo(f"\nShowing {len(vms)} of {total} total VMs")
        
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@cli.group()
def providers():
    """Provider management commands"""
    pass

@providers.command()
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def list(ctx, output):
    """List supported providers"""
    try:
        factory = ctx.obj['container'].get('cloud_provider_factory')
        supported_providers = factory.get_supported_providers()
        
        if output == 'json':
            click.echo(json.dumps({
                'supported_providers': supported_providers,
                'count': len(supported_providers)
            }, indent=2))
        else:
            if not supported_providers:
                click.echo("No providers available.")
                return
            
            table_data = []
            for provider in supported_providers:
                try:
                    info = factory.get_provider_info(provider)
                    table_data.append([
                        provider.upper(),
                        info['class'],
                        ', '.join(info['available_regions'][:3]) + ('...' if len(info['available_regions']) > 3 else ''),
                        '✅' if factory.validate_all_providers().get(provider, False) else '❌'
                    ])
                except Exception:
                    table_data.append([provider.upper(), 'Unknown', 'Unknown', '❌'])
            
            headers = ['Provider', 'Class', 'Regions', 'Status']
            click.echo(tabulate(table_data, headers=headers, tablefmt='grid'))
        
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@providers.command()
@click.argument('provider')
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def info(ctx, provider, output):
    """Get detailed provider information"""
    try:
        factory = ctx.obj['container'].get('cloud_provider_factory')
        info = factory.get_provider_info(provider)
        
        if output == 'json':
            click.echo(json.dumps(info, indent=2))
        else:
            data = [
                ['Name', info['name']],
                ['Class', info['class']],
                ['Module', info['module']],
                ['Available Regions', ', '.join(info['available_regions'])],
                ['Auto Scaling', '✅' if info['capabilities']['auto_scaling'] else '❌'],
                ['Load Balancing', '✅' if info['capabilities']['load_balancing'] else '❌'],
                ['Backup', '✅' if info['capabilities']['backup'] else '❌'],
                ['Monitoring', '✅' if info['capabilities']['monitoring'] else '❌']
            ]
            
            click.echo(tabulate(data, headers=['Property', 'Value'], tablefmt='grid'))
        
    except ValueError as e:
        click.echo(f"❌ Provider not found: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@cli.group()
def cost():
    """Cost estimation commands"""
    pass

@cost.command()
@click.argument('provider')
@click.option('--cpu-cores', '-c', type=int, default=2, help='CPU cores')
@click.option('--memory-gb', '-m', type=int, default=4, help='Memory in GB')
@click.option('--storage-gb', '-s', type=int, default=50, help='Storage in GB')
@click.option('--hours', '-h', type=int, default=24, help='Number of hours')
@click.option('--instance-type', '-t', help='Instance type for more accurate pricing')
@click.pass_context
def estimate(ctx, provider, cpu_cores, memory_gb, storage_gb, hours, instance_type):
    """Estimate cost for VM configuration"""
    try:
        facade = ctx.obj['facade']
        
        from domain.value_objects.resource_spec import ResourceSpec
        resource_spec = ResourceSpec(cpu_cores, memory_gb, storage_gb)
        
        cost_calculator = ctx.obj['container'].get('cost_calculator')
        cost = cost_calculator.calculate_estimated_cost(provider, resource_spec, hours, instance_type)
        
        # Calculate different time periods
        hourly_cost = cost_calculator.calculate_estimated_cost(provider, resource_spec, 1, instance_type)
        daily_cost = cost_calculator.calculate_estimated_cost(provider, resource_spec, 24, instance_type)
        monthly_cost = cost_calculator.calculate_monthly_cost(provider, resource_spec, instance_type)
        annual_cost = cost_calculator.calculate_annual_cost(provider, resource_spec, instance_type)
        
        data = [
            ['Configuration', f"{cpu_cores} vCPU, {memory_gb}GB RAM, {storage_gb}GB Storage"],
            ['Provider', provider.upper()],
            ['Instance Type', instance_type or 'Default'],
            ['', ''],  # Separator
            ['Hourly Cost', f"${hourly_cost.amount}"],
            ['Daily Cost', f"${daily_cost.amount}"],
            ['Monthly Cost', f"${monthly_cost.amount}"],
            ['Annual Cost', f"${annual_cost.amount}"],
            ['', ''],  # Separator
            [f'Custom ({hours}h)', f"${cost.amount}"]
        ]
        
        click.echo(tabulate(data, headers=['Period', 'Cost'], tablefmt='grid'))
        
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@cost.command()
@click.option('--cpu-cores', '-c', type=int, default=2, help='CPU cores')
@click.option('--memory-gb', '-m', type=int, default=4, help='Memory in GB')
@click.option('--storage-gb', '-s', type=int, default=50, help='Storage in GB')
@click.option('--hours', '-h', type=int, default=720, help='Number of hours (default: 1 month)')
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def compare(ctx, cpu_cores, memory_gb, storage_gb, hours, output):
    """Compare costs across all providers"""
    try:
        facade = ctx.obj['facade']
        costs = facade.compare_providers(cpu_cores, memory_gb, storage_gb, hours)
        
        if output == 'json':
            click.echo(json.dumps({
                'configuration': {
                    'cpu_cores': cpu_cores,
                    'memory_gb': memory_gb,
                    'storage_gb': storage_gb,
                    'hours': hours
                },
                'costs': {provider: float(cost) for provider, cost in costs.items()}
            }, indent=2))
        else:
            if not costs:
                click.echo("No cost data available.")
                return
            
            # Sort by cost
            sorted_costs = sorted(costs.items(), key=lambda x: x[1])
            
            table_data = []
            for i, (provider, cost) in enumerate(sorted_costs):
                rank = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else ""
                table_data.append([
                    f"{rank} {provider.upper()}",
                    f"${cost}",
                    f"${cost/hours:.4f}" if hours > 0 else "N/A"
                ])
            
            headers = ['Provider', f'Total Cost ({hours}h)', 'Hourly Rate']
            click.echo(tabulate(table_data, headers=headers, tablefmt='grid'))
            
            # Show savings
            cheapest = sorted_costs[0][1]
            most_expensive = sorted_costs[-1][1]
            savings = most_expensive - cheapest
            savings_percent = (savings / most_expensive) * 100 if most_expensive > 0 else 0
            
            click.echo(f"\n💰 Maximum savings: ${savings:.2f} ({savings_percent:.1f}%)")
        
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@cli.group()
def system():
    """System management commands"""
    pass

@system.command()
@click.option('--output', '-o', type=click.Choice(['table', 'json']), default='table', help='Output format')
@click.pass_context
def stats(ctx, output):
    """Show system statistics"""
    try:
        facade = ctx.obj['facade']
        stats = facade.get_system_statistics()
        
        if output == 'json':
            click.echo(json.dumps(stats, indent=2))
        else:
            # General stats
            general_data = [
                ['Total VMs', stats.get('total_vms', 0)],
                ['Supported Providers', ', '.join(stats.get('supported_providers', []))],
                ['Total Estimated Cost', f"${stats.get('total_estimated_cost', 0):.2f}"],
                ['Total Actual Cost', f"${stats.get('total_actual_cost', 0):.2f}"]
            ]
            
            click.echo("📊 General Statistics:")
            click.echo(tabulate(general_data, headers=['Metric', 'Value'], tablefmt='grid'))
            
            # VMs by provider
            if 'by_provider' in stats and stats['by_provider']:
                click.echo("\n🏗️ VMs by Provider:")
                provider_data = [[provider.upper(), count] for provider, count in stats['by_provider'].items()]
                click.echo(tabulate(provider_data, headers=['Provider', 'Count'], tablefmt='simple'))
            
            # VMs by status
            if 'by_status' in stats and stats['by_status']:
                click.echo("\n📈 VMs by Status:")
                status_data = [[status, count] for status, count in stats['by_status'].items()]
                click.echo(tabulate(status_data, headers=['Status', 'Count'], tablefmt='simple'))
        
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)

@system.command()
@click.pass_context
def health(ctx):
    """Check system health"""
    try:
        container = ctx.obj['container']
        
        # Check critical services
        services_status = {}
        critical_services = [
            'vm_repository',
            'cloud_provider_factory',
            'cost_calculator',
            'provision_vm_use_case'
        ]
        
        for service_name in critical_services:
            try:
                service = container.get(service_name)
                services_status[service_name] = '✅ Healthy'
            except Exception as e:
                services_status[service_name] = f'❌ Error: {e}'
        
        # Check providers
        factory = container.get('cloud_provider_factory')
        provider_validation = factory.validate_all_providers()
        
        click.echo("🏥 System Health Check:")
        click.echo()
        
        # Services health
        click.echo("📋 Services:")
        service_data = [[service, status] for service, status in services_status.items()]
        click.echo(tabulate(service_data, headers=['Service', 'Status'], tablefmt='simple'))
        
        click.echo()
        
        # Providers health
        click.echo("🌐 Providers:")
        provider_data = []
        for provider, is_valid in provider_validation.items():
            status = '✅ Valid' if is_valid else '❌ Invalid'
            provider_data.append([provider.upper(), status])
        
        click.echo(tabulate(provider_data, headers=['Provider', 'Status'], tablefmt='simple'))
        
        # Overall status
        all_services_healthy = all('✅' in status for status in services_status.values())
        all_providers_valid = all(provider_validation.values())
        
        click.echo()
        if all_services_healthy and all_providers_valid:
            click.echo("🎉 System is healthy!")
        else:
            click.echo("⚠️  System has issues that need attention.")
            sys.exit(1)
        
    except Exception as e:
        click.echo(f"❌ Health check failed: {e}", err=True)
        sys.exit(1)

def main():
    """Entry point for CLI"""
    cli()

if __name__ == '__main__':
    main()