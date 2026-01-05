'''
MIT License

Copyright (c) 2025 Valmet Automation - Finland (https://www.valmet.com)
Copyright (c) 2025 Mika Karaila, mika.karaila@valmet.com

OPC UA for MCP is example given for OPC Foundation

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
'''
#
# This FASTMCP Server is example. Production readiness will need some improvements.
#
# Scalability:
# Browsing address space will produce too big result response. Use of file recommended.
# Same with the time series data if your read wide range history (start time - end time).
#
# Cerfificate meta data marked as TODO adjust those according your organization etc.
# Write value, copy value are working only with some simple basic types.
#
# Authentification uses environment variables, you have to add these according your server
# USERNAME & # PASSWORD
#
# KNOWN PROBLEMS:
# TODO Fix connect with USERNAME & PASSWORD or SECURE with certificate not working.
#      Company security settings can cause this.
#
# TODO FIX & TEST Discovery is not tested, some interoperability issue with asyncua and discovery server.
#

import os
import sys
from pathlib import Path
import socket
import logging
from fastmcp import FastMCP
import mcp.types as types
from typing import Any, Dict, List
import json
from datetime import datetime, timedelta
import asyncio
from asyncua import Client, ua
from asyncua.ua.uaerrors import BadServiceUnsupported
# Needed for certificates
from cryptography.x509.oid import ExtendedKeyUsageOID
from asyncua.crypto.cert_gen import setup_self_signed_certificate, load_certificate
from cryptography.hazmat.primitives import serialization

USE_TRUST_STORE = True
PKI = 1

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("opcua4mcp")

class OPCUAManager:
    """Manages OPC UA client connections and operations"""
   
    def __init__(self):
        self.clients: Dict[str, Client] = {}
        self.connections: Dict[str, bool] = {}

    async def connect_server(self, server_id: str, server_url: str) -> bool:
        """Connect to an OPC UA server as Anonymous"""
        try:
            if server_id in self.clients and self.connections.get(server_id):
                logger.info(f"Server {server_id} already connected")
                return True
           
            client = Client(url=server_url)
            await client.connect()
           
            self.clients[server_id] = client
            self.connections[server_id] = True
           
            logger.info(f"Connected to OPC UA server {server_id}: {server_url}")
           
            return True
           
        except Exception as e:
            logger.error(f"Failed to connect, error: " + str(e))
            return False

    async def connect_server_username_and_passwd(self, server_id: str, server_url: str) -> bool:
        """Connect to an OPC UA server, using username and password"""
        try:
            await create_client_certificate() # CHECK TODO for setting up content for your company
            if server_id in self.clients and self.connections.get(server_id):
                logger.info(f"Server {server_id} already connected")
                return True
            hostname = socket.gethostname()
            client = Client(url=server_url)
            client.application_uri = "urn:" + hostname + ":MCP:OPCUA_Client"
            client.secure_channel_timeout = 10000
            client.session_timeout = 10000
            # Environment variables are defined inside claude_desktop_config.json
            # TODO set environment variables, server specific
            #username = os.getenv("USERNAME")
            #password = os.getenv("PASSWORD")
            #client.set_user(username)
            #client.set_password(password)
            #
            # TODO Remove, fixed testing USERNAME & PASSWORD
            client.set_user("test")
            client.set_password("test")
            # Connect with all parameters set above
            await client.connect()
            self.clients[server_id] = client
            self.connections[server_id] = True
            logger.info("Connected with username & password to OPC UA server {server_id}: {server_url} as {username}")
            return True

        except Exception as e:
            logger.error("Failed to connect, error: " + str(e))
            return False

    async def connect_server_secure(self, server_id: str, server_url: str) -> bool:
        """Connect to an OPC UA server, using username & password and certificate"""
        try:
            await create_client_certificate() # CHECK TODO for setting up content for your company
            if server_id in self.clients and self.connections.get(server_id):
                logger.info(f"Server {server_id} already connected")
                return True
            hostname = socket.gethostname()
            client = Client(url=server_url)
            client.application_uri = "urn:" + hostname + ":MCP:OPCUA_Client"
            # Three certificate files are created at first start: MCP_cert.der, MCP_cert.pem and MCP_key.pem
            cert_base = Path(os.getcwd())
            cert = Path(cert_base / f"MCP_cert.der")
            key = Path(cert_base / f"MCP_key.pem")
            # Simulation server optional TODO needed or not?
            logger.info("Client security: " + "Basic256Sha256,SignAndEncrypt," + str(cert) + "," + str(key))
            await client.set_security_string("Basic256Sha256,SignAndEncrypt," + str(cert) + "," + str(key))
            client.secure_channel_timeout = 10000
            client.session_timeout = 10000
            # Environment variables are defined inside claude_desktop_config.json
            # TODO set variables
            #username = os.getenv("USERNAME")
            #password = os.getenv("PASSWORD")
            #client.set_user(username)
            #client.set_password(password)
            # TODO Remove next 2 lines, used for testing
            client.set_user("test")
            client.set_password("test")
            # Connect with all parameters set above
            await client.connect()
            self.clients[server_id] = client
            self.connections[server_id] = True
            logger.info("Connected with username & password and certificate to OPC UA server {server_id}: {server_url} as {username}")
            return True

        except Exception as e:
            logger.error("Failed to connect, error: " + str(e))
            return False

    async def disconnect_server(self, server_id: str) -> bool:
        """Disconnect from the OPC UA server"""
        try:
            if server_id in self.clients:
                await self.clients[server_id].disconnect()
                del self.clients[server_id]
                self.connections[server_id] = False
                logger.info(f"Disconnected from server {server_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error disconnecting from {server_id} error: " + str(e))
            return False
   
    async def is_connected(self, server_id: str) -> bool:
        """Check if server is connected"""
        return self.connections.get(server_id, False)

    async def discover_servers(self, hostname: str) -> Any:
        """Use discovery server to find OPC UA servers"""
        try:
            logger.info(f"Using {hostname} for discovery")
            client_discovery = Client(url=hostname)
            response_list = []
            params = ua.FindServersOnNetworkParameters()
            async with client_discovery:
                try:
                    servers = await client_discovery.find_servers_on_network(params)
                    for server in servers:
                        #server_info = client_discovery.read_attributes(server)
                        logger.info(f"Found server: {server.DiscoveryUrls}")
                        response_list.append(server.DiscoveryUrls)
                except BadServiceUnsupported:
                    logger.error(f"Discovery is not supported")
                    raise
        except Exception as e:
            logger.error(f"Error discovering servers from {hostname}, error: " + str(e))
            raise

        return response_list

    async def read_node_value(self, server_id: str, node_id: str) -> Any:
        """Read value from a specific node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
            client = self.clients[server_id]
            node = client.get_node(node_id)
            value = await node.read_value()
            return value
           
        except Exception as e:
            logger.error(f"Failed to read node {node_id} from {server_id} error: " + str(e))
            raise

    async def write_node_value(self, server_id: str, to_node_id: str, value: str, data_type: str) -> bool:
        """Write value to a specific node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            var = client.get_node(to_node_id)
            #logger.warning("Set variable writable: " + str(var))
            #await var.set_writable(True)
            logger.info("Node: " + str(var))
            # TODO Needs some fixing
            # Convert value based on data type
            if data_type:
                data_type_map = {
                    "Boolean": ua.VariantType.Boolean,
                    "Int64": ua.VariantType.Int64,
                    "Int32": ua.VariantType.Int32,
                    "Int16": ua.VariantType.Int16,
                    "UInt32": ua.VariantType.UInt32,
                    "UInt16": ua.VariantType.UInt16,
                    "Byte": ua.VariantType.Byte,
                    "SByte": ua.VariantType.SByte,
                    "Float": ua.VariantType.Float,
                    "Double": ua.VariantType.Double,
                    "String": ua.VariantType.String,
                }
                logger.info("Mapping data type: " + data_type)
                variant_type = data_type_map.get(data_type, ua.VariantType.String)
                logger.info("Variant type: " + str(variant_type))
                if (data_type == "Float" or data_type == "Double"):
                    dv = ua.DataValue(ua.Variant(float(value), variant_type))
                elif (data_type == "String"):
                    dv = ua.DataValue(ua.Variant(value, variant_type))
                else:
                    dv = ua.DataValue(ua.Variant(int(value), variant_type))
                old = await var.read_data_value()
                logger.warning("Old data value: " + str(old))
                #await var.write_attribute(ua.AttributeIds.Value, old)
                #dv.ServerTimestamp = None
                #dv.SourceTimestamp = None
                logger.warning("New data value: " + str(dv))
                #old.Value.Value = dv.Value.Value
                logger.warning("Writing old value...")
                await var.write_attribute(ua.AttributeIds.Value, old)
                logger.warning("New data value: " + str(dv))
                logger.warning("Writing new value...")
                await var.write_value(dv)
                #await var.write_value(value, variant_type)
                logger.info("Write done!")
            elif data_type == "i=1":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Boolean))
                await var.write_value(dv)
            elif data_type == "i=6":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Int32))
                await var.write_value(dv)
            elif data_type == "i=4":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Int16))
                await var.write_value(dv)
            elif data_type == "i=2":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.SByte))
                await var.write_value(dv)
            elif data_type == "i=7":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.UInt32))
                await var.write_value(dv)
            elif data_type == "i=5":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.UInt16))
                await var.write_value(dv)
            elif data_type == "i=3":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Byte))
                await var.write_value(dv)
            elif data_type == "i=1":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Boolean))
                await var.write_value(dv)
            elif data_type == "i=10":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Float))
                await var.write_value(dv)
            elif data_type == "i=11":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.Double))
                await var.write_value(dv)
            elif data_type == "i=12":
                dv = ua.DataValue(ua.Variant(value, ua.VariantType.String))
                await var.write_value(dv)
            else:
                #await node.write_value(value)
                # Copy value WORKS
                logger.warning("Copying value...")
                newvalue = await var.read_data_value()
                await var.write_value(newvalue)
            
            # Verify write
            new_value = await var.read_data_value()
            logger.info(f"Successfully write to node {to_node_id}, value: {value} new value: {new_value.Value.Value}")
            #result = f"Successfully write to node {to_node_id} from node {from_node_id} value: {new_value.Value.Value}"
            #result += json.dumps({
            #    'from_node_id': from_node_id,
            #    'to_node_id': to_node_id,
            #    'value': str(new_value.Value.Value)
            #}, indent=2)
            return True

        except Exception as e:
            logger.error(f"Failed to write node: {to_node_id} value: {value} data type: {data_type}. {server_id} error: " + str(e))
            return False

    async def copy_node_value_from_node_to_node(self, server_id: str, from_node_id: str, to_node_id: str) -> Any:
        """Copy node value to an another node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            node = client.get_node(from_node_id)
            node2 = client.get_node(to_node_id)
            # Copy value
            newvalue = await node.read_data_value()
            await node2.write_value(newvalue)
            return True

        except Exception as e:
            logger.error(f"Failed to write node {to_node_id} from {server_id} error: " + str(e))
            return False

    async def read_multiple_nodes(self, server_id: str, node_ids: List[str]) -> Dict[str, Any]:
        """Read values from multiple nodes"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            nodes = [client.get_node(node_id) for node_id in node_ids]
            values = await client.read_values(nodes)
           
            return dict(zip(node_ids, values))
           
        except Exception as e:
            logger.error(f"Failed to read multiple nodes from {server_id} error: " + str(e))
            raise
   
    async def browse_nodes(self, server_id: str, root_node: str = "i=85", max_depth: int = 3) -> List[Dict[str, Any]]:
        """Browse nodes starting from root node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            root = client.get_node(root_node)
            nodes_info = []
           
            async def browse_recursive(node, depth=0):
                if depth > max_depth:
                    return
               
                try:
                    node_id = node.nodeid.to_string()
                    display_name = await node.read_display_name()
                    node_class = await node.read_node_class()
                   
                    # Try to read value if it's a variable
                    value = None
                    try:
                        if node_class == ua.NodeClass.Variable:
                            value = await node.read_value()
                            # Convert non-serializable types to string
                            if not isinstance(value, (str, int, float, bool, type(None))):
                                value = str(value)
                    except:
                        pass
                   
                    node_info = {
                        'node_id': node_id,
                        'display_name': display_name.Text,
                        'node_class': node_class.name,
                        'depth': depth,
                        'value': value
                    }
                    nodes_info.append(node_info)
                   
                    # Browse children
                    children = await node.get_children()
                    for child in children:
                        await browse_recursive(child, depth + 1)
                       
                except Exception as e:
                    logger.error(f"Error browsing node: " + str(e))
           
            await browse_recursive(root)
            # TODO Does not work with large address space, context will overflow, use file instead of memory
            return nodes_info
           
        except Exception as e:
            logger.error(f"Failed to browse nodes from server {server_id}, root node: {root}. {server_id} error: " + str(e))
            raise
   
    async def get_node_info(self, server_id: str, node_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            node = client.get_node(node_id)
           
            # Read various node attributes
            display_name = await node.read_display_name()
            node_class = await node.read_node_class()
            browse_name = await node.read_browse_name()
           
            node_info = {
                'node_id': node_id,
                'display_name': display_name.Text,
                'browse_name': f"{browse_name.NamespaceIndex}:{browse_name.Name}",
                'node_class': node_class.name,
            }
           
            # Add value if it's a variable
            try:
                if node_class == ua.NodeClass.Variable:
                    value = await node.read_value()
                    data_type = await node.read_data_type()
                    node_info['value'] = str(value) if not isinstance(value, (str, int, float, bool, type(None))) else value
                    node_info['data_type'] = data_type.to_string()
                   
                    # Check if node supports historical data
                    try:
                        historizing = await node.read_attribute(ua.AttributeIds.Historizing)
                        node_info['historizing'] = historizing.Value.Value
                    except:
                        node_info['historizing'] = False
                       
            except Exception as e:
                node_info['value_error'] = str(e)
           
            # Add description if available
            try:
                description = await node.read_description()
                if description and description.Text:
                    node_info['description'] = description.Text
            except:
                pass
           
            return node_info
           
        except Exception as e:
            logger.error(f"Failed to get node info for {node_id} from {server_id} error: " + str(e))
            raise
   

    async def read_history_raw(self, server_id: str, node_id: str, start_time: datetime, end_time: datetime, max_values: int = 1000
    ) -> List[Dict[str, Any]]:
        """Read raw historical data from a node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            node = client.get_node(node_id)
           
            # Create history read request
            details = ua.ReadRawModifiedDetails()
            details.StartTime = start_time
            details.EndTime = end_time
            details.NumValuesPerNode = max_values
            details.IsReadModified = False
            details.ReturnBounds = True
           
            # Read history
            result = await node.history_read(details)
           
            # Process the result
            history_data = []
            if result.HistoryData and result.HistoryData.DataValues:
                for data_value in result.HistoryData.DataValues:
                    history_entry = {
                        'timestamp': data_value.SourceTimestamp.isoformat() if data_value.SourceTimestamp else None,
                        'server_timestamp': data_value.ServerTimestamp.isoformat() if data_value.ServerTimestamp else None,
                        'value': str(data_value.Value.Value) if not isinstance(data_value.Value.Value, (str, int, float, bool, type(None))) else data_value.Value.Value,
                        'status_code': data_value.StatusCode.name if hasattr(data_value.StatusCode, 'name') else str(data_value.StatusCode)
                    }
                    history_data.append(history_entry)
           
            logger.info(f"Read {len(history_data)} historical values from {node_id}")
            return history_data
           
        except Exception as e:
            logger.error(f"Failed to read history from node {node_id} on {server_id} error: " + str(e))
            raise
   
    async def read_history_processed(self, server_id: str, node_id: str, 
                                     start_time: datetime, end_time: datetime, processing_interval: timedelta,
                                     aggregate_type: ua.ObjectIds = ua.ObjectIds.AggregateFunction_Average
    ) -> List[Dict[str, Any]]:
        """Read processed (aggregated) historical data from a node"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
           
            client = self.clients[server_id]
            node = client.get_node(node_id)
           
            # Create aggregates to read
            aggregates = ua.AggregateConfiguration()
           
            # Create history read request for processed data
            details = ua.ReadProcessedDetails()
            details.StartTime = start_time
            details.EndTime = end_time
            details.ProcessingInterval = processing_interval.total_seconds() * 1000  # Convert to milliseconds
            #details.AggregateType = [client.get_node(aggregate_type)]
            details.AggregateType = [
                #ua.NodeId.from_string("ns=0;i="+ str(ua.ObjectIds.AggregateFunction_Minimum)),
                #ua.NodeId.from_string("ns=0;i="+ str(ua.ObjectIds.AggregateFunction_Maximum)),
                ua.NodeId.from_string("ns=0;i="+ str(ua.ObjectIds.AggregateFunction_Average))
            ]
            details.AggregateConfiguration = aggregates
           
            # Read processed history
            result = await node.history_read(details)
           
            # Process the result
            history_data = []
            if result.HistoryData and result.HistoryData.DataValues:
                for data_value in result.HistoryData.DataValues:
                    history_entry = {
                        'timestamp': data_value.SourceTimestamp.isoformat() if data_value.SourceTimestamp else None,
                        'server_timestamp': data_value.ServerTimestamp.isoformat() if data_value.ServerTimestamp else None,
                        'value': str(data_value.Value.Value) if not isinstance(data_value.Value.Value, (str, int, float, bool, type(None))) else data_value.Value.Value,
                        'status_code': data_value.StatusCode.name if hasattr(data_value.StatusCode, 'name') else str(data_value.StatusCode)
                    }
                    history_data.append(history_entry)
           
            logger.info(f"Read {len(history_data)} processed historical values from {node_id}")
            return history_data
           
        except Exception as e:
            logger.error(f"Failed to read processed history from node {node_id} on {server_id} error: " + str(e))
            raise
   
    async def read_history_at_times(self, server_id: str, node_id: str, timestamps: List[datetime]) -> List[Dict[str, Any]]:
        """Read historical data at specific timestamps"""
        try:
            if server_id not in self.clients or not self.connections.get(server_id):
                raise Exception(f"Server {server_id} not connected")
            client = self.clients[server_id]
            node = client.get_node(node_id)
           
            # Create history read request for specific times
            details = ua.ReadAtTimeDetails()
            details.ReqTimes = timestamps
            details.UseSimpleBounds = True
           
            # Read history at times
            result = await node.history_read(details)
           
            # Process the result
            history_data = []
            if result.HistoryData and result.HistoryData.DataValues:
                for i, data_value in enumerate(result.HistoryData.DataValues):
                    history_entry = {
                        'requested_timestamp': timestamps[i].isoformat() if i < len(timestamps) else None,
                        'timestamp': data_value.SourceTimestamp.isoformat() if data_value.SourceTimestamp else None,
                        'server_timestamp': data_value.ServerTimestamp.isoformat() if data_value.ServerTimestamp else None,
                        'value': str(data_value.Value.Value) if not isinstance(data_value.Value.Value, (str, int, float, bool, type(None))) else data_value.Value.Value,
                        'status_code': data_value.StatusCode.name if hasattr(data_value.StatusCode, 'name') else str(data_value.StatusCode)
                    }
                    history_data.append(history_entry)
           
            logger.info(f"Read historical values at {len(timestamps)} specific times from {node_id}")
            return history_data
           
        except Exception as e:
            logger.error(f"Failed to read history at times from node {node_id} on {server_id} error: " + str(e))
            raise

# Initialize the OPC UA manager
opcua_manager = OPCUAManager()
app = FastMCP("opcua4mcp")

@app.tool()
async def connect_opcua_server(server_id: str, server_url: str):
    success = await opcua_manager.connect_server(server_id, server_url)
    if success:
        result = f"Successfully connected to OPC UA server '{server_id}' at {server_url}"
    else:
        result = f"Failed to connect to OPC UA server '{server_id}' at {server_url}"
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def connect_opcua_server_username_and_password(server_id: str, server_url: str):
    # NOTE username and passwd are stored into the environment variables
    success = await opcua_manager.connect_server_username_and_passwd(server_id, server_url) 
    if success:
        result = f"Successfully connected to OPC UA server '{server_id}' at {server_url}"
    else:
        result = f"Failed to connect to OPC UA server '{server_id}' at {server_url}"
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def connect_opcua_server_secure(server_id: str, server_url: str):
    success = await opcua_manager.connect_server_secure(server_id, server_url)
    if success:
        result = f"Successfully authenticated connected to OPC UA server '{server_id}' at {server_url}"
    else:
        result = f"Failed to connect authenticated to OPC UA server '{server_id}' at {server_url}"
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def disconnect_opcua_server(server_id: str):
    success = await opcua_manager.disconnect_server(server_id)
    if success:
        result = f"Successfully disconnected from OPC UA server '{server_id}'"
    else:
        result = f"Failed to disconnect from server '{server_id}' (may not have been connected)"
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def discover_opcua_servers(hostname: str):
    servers = await opcua_manager.discover_servers(hostname="opc.tcp://localhost:4840")
    result = f"Found {len(servers)} from network using '{hostname}':\n\n"
    result += json.dumps(servers, indent=2)
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def browse_opcua_nodes(server_id: str, root_node: str="i=85", max_depth: int=3):    
    nodes = await opcua_manager.browse_nodes(server_id, root_node, max_depth)
    result = f"Found {len(nodes)} nodes on server '{server_id}':\n\n"
    result += json.dumps(nodes, indent=2)
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def read_node_value(server_id: str, node_id: str):
    value = await opcua_manager.read_node_value(server_id, node_id)
    result = f"Node {node_id} on server '{server_id}': {value}"
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def get_node_info(server_id: str, node_id: str):
    info = await opcua_manager.get_node_info(server_id, node_id)
    result = f"Node information for {node_id} on server '{server_id}':\n\n"
    result += json.dumps(info, indent=2)
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def read_multiple_opcua_nodes(server_id: str, node_ids: List[str]):
    values = await opcua_manager.read_multiple_nodes(server_id, node_ids)
    result = f"Read {len(values)} nodes from server '{server_id}':\n\n"
    result += json.dumps(values, indent=2)
           
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def connected_servers():
        connected_servers= {server_id: connected
                for server_id, connected in opcua_manager.connections.items()
        }
           
        result = "Connected OPC UA servers:\n\n"
        result += json.dumps(connected_servers, indent=2)
           
        return [types.TextContent(type="text", text=result)]

@app.tool()
async def write_opcua_value(server_id: str, to_node_id: str, value: str, data_type: str):
    """
    Write value to an OPC UA node
    
    Args:
        from_node_id: Node ID to read value
        to_node_id: Node ID to write to
        value: Value to write
        data_type: Optional data type (Boolean, Int32, Double, String, etc.)
    
    Returns:
        Result with write status
    """
    
    try:
        success = await opcua_manager.write_node_value(server_id, to_node_id, value, data_type)
        if success:
            result = f"Successfully write value to OPC UA server {server_id} to {to_node_id} value {value}"
        else:
            result = f"Failed to write value to OPC UA server {server_id} to {to_node_id} value {value}"
        return [types.TextContent(type="text", text=result)]
    
    except Exception as e:
        return {"error": f"Write to {to_node_id} failed: {str(e)}"}

@app.tool()
async def copy_opcua_value_from_node_to_node(server_id: str, from_node_id: str, to_node_id: str):
    """
    Copy node value to an another node
    
    Args:
        from_node_id: Node ID to read value
        to_node_id: Node ID to write to
        
    Returns:
        Result with write status
    """
    try:
        success = await opcua_manager.copy_node_value_from_node_to_node(server_id, from_node_id, to_node_id)
        if success:
            result = f"Successfully copied value, OPC UA server {server_id} from node {from_node_id} to {to_node_id}"
        else:
            result = f"Failed to copy value, OPC UA server {server_id} from node {from_node_id} to {to_node_id}"
        return [types.TextContent(type="text", text=result)]
    
    except Exception as e:
        return {"error": f"Copy failed: {str(e)}"}

@app.tool()
async def read_history_raw(server_id: str, node_id: str, starttime: str, endtime: str, max_values: int=1000):
    start_time = datetime.fromisoformat(starttime.replace('Z', '+00:00'))
    end_time = datetime.fromisoformat(endtime.replace('Z', '+00:00'))
    history_data = await opcua_manager.read_history_raw(
        server_id, node_id, start_time, end_time, max_values
    )
    result = f"Raw historical data for {node_id} on server '{server_id}':\n"
    result += f"Period: {start_time.isoformat()} to {end_time.isoformat()}\n"
    result += f"Retrieved {len(history_data)} values\n\n"
    result += json.dumps(history_data, indent=2)
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def read_history_processed(server_id: str, node_id: str, starttime: str, endtime: str, interval_seconds: int=3600, aggregate_type_str: str="Average"):
    start_time = datetime.fromisoformat(starttime.replace('Z', '+00:00'))
    end_time = datetime.fromisoformat(endtime.replace('Z', '+00:00'))
   
    # Map aggregate type string to OPC UA ObjectIds
    aggregate_map = {
        "Average": ua.ObjectIds.AggregateFunction_Average,
        "Maximum": ua.ObjectIds.AggregateFunction_Maximum,
        "Minimum": ua.ObjectIds.AggregateFunction_Minimum,
        "Total": ua.ObjectIds.AggregateFunction_Total,
        "Count": ua.ObjectIds.AggregateFunction_Count
    }
    aggregate_type = aggregate_map.get(aggregate_type_str, ua.ObjectIds.AggregateFunction_Average)
    processing_interval = timedelta(seconds=interval_seconds)
    history_data = await opcua_manager.read_history_processed(
        server_id, node_id, start_time, end_time, processing_interval, aggregate_type
    )
    result = f"Processed historical data for {node_id} on server '{server_id}':\n"
    result += f"Period: {start_time.isoformat()} to {end_time.isoformat()}\n"
    result += f"Aggregate: {aggregate_type_str}, Interval: {interval_seconds}s\n"
    result += f"Retrieved {len(history_data)} values\n\n"
    result += json.dumps(history_data, indent=2)
   
    return [types.TextContent(type="text", text=result)]

@app.tool()
async def read_history_at_times(server_id: str, node_id: str, timestamp_strings: List[str]):
    # Parse timestamps
    timestamps = []
    for ts_str in timestamp_strings:
        timestamps.append(datetime.fromisoformat(ts_str.replace('Z', '+00:00')))
   
    history_data = await opcua_manager.read_history_at_times(
        server_id, node_id, timestamps
    )
    result = f"Historical data at specific times for {node_id} on server '{server_id}':\n"
    result += f"Requested {len(timestamps)} timestamps\n"
    result += f"Retrieved {len(history_data)} values\n\n"
    result += json.dumps(history_data, indent=2)
   
    return [types.TextContent(type="text", text=result)]

async def create_client_certificate():
	#logger.getLogger('asyncua').setLevel(logger.ERROR)
	#logger.basicConfig(level=logger.ERROR)
    cert_base = Path(os.getcwd())
    cert = Path(cert_base / f"MCP_cert.der")
    private_key = Path(cert_base / f"MCP_key.pem")
    #cert_base = Path(__file__).parent
    #cert = Path(cert_base / f"MCP_cert.der")
    #private_key = Path(cert_base / f"MCP_key.pem")
    if (os.path.exists(cert) and os.path.exists(private_key)):
        logger.warning(f"Certificate files existing: {str(cert)} and {str(private_key)}")
        logger.warning(f"To regenerate with new content remove existing ones")
        return

    rc = -1
    if (int(PKI) == 0):
        logger.info("Not using PKI folder structure, absolute file paths used")
        USE_TRUST_STORE = False
    else:
        logger.info("Using PKI folder structure, certificate file basename must be used!")
        USE_TRUST_STORE = True

    if USE_TRUST_STORE:
		# Create folders needed
		# PKI TRUSTED FOLDER
        path = os.path.join(os.getcwd(), "certificates/PKI/trusted/certs")
		# Create PKI folder structure for trusted certificates
        try:
            os.makedirs(path, exist_ok=True)
            logger.info("PKI trusted certificates folder: " + path + " created successfully")
            logger.warning("Remember to copy server public certificate to PKI trusted certificates folder: " + path)
        except OSError as error:
            logger.error("PKI trusted certificates folder '%s' can not be created! Error: '%s'" % path, str(error))
		# PKI OWN CERTIFICATE
        path = os.path.join(os.getcwd(), "certificates/PKI/own/certs")
		# Create PKI folder structure for trusted certificates
        try:
            os.makedirs(path, exist_ok=True)
            logger.info("PKI own certificates folder: " + path + " created successfully")
        except OSError as error:
            logger.error("PKI own certificates folder '%s' can not be created! Error: '%s'" % path, str(error))
		# PKI PRIVATE KEY FOLDER
        path = os.path.join(os.getcwd(), "certificates/PKI/own/private")
		# Create PKI folder structure for trusted certificates
        try:
            os.makedirs(path, exist_ok=True)
            logger.info("PKI own private key folder: " + path+ " created successfully")
        except OSError as error:
            logger.error("PKI own private key folder '%s' can not be created! Error: '%s'" % path, str(error))

    #cert_base = Path(__file__).parent
    #cert = Path(cert_base / f"MCP_cert.der")
    #private_key = Path(cert_base / f"MCP_key.pem")
    cert_base = Path(os.getcwd())
    cert = Path(cert_base / f"MCP_cert.der")
    private_key = Path(cert_base / f"MCP_key.pem")
	# Example value:
	# C:/users/karaimi/.prosysopc/prosys-opc-ua-simulation-server/PKI/CA/private/SimulationServer@H7Q8Q13_2048.der
	# or with PKI
	# SimulationServer@H7Q8Q13_2048.der
	
    if USE_TRUST_STORE:
        cwd = Path(os.getcwd())
        cert_trust_store = os.path.join(cwd, f"certificates/PKI/own/certs/MCP_cert.der")
        private_key_trust_store = os.path.join(cwd, f"certificates/PKI/own/private/MCP_key.pem")
		#server_cert = os.path.join(os.getcwd(), f"certificates/PKI/trusted/certs/" + scert) # SimulationServer@H7Q8Q13_2048.der")
        logger.warning("Copy server certificate to folder: " + os.path.join(os.getcwd(), f"certificates/PKI/trusted/certs/"))
    logger.info("Using self signed certificate:   " + str(cert))
    logger.info("Using private key:               " + str(private_key))
	
    host_name = socket.gethostname()
    client_app_uri = f"urn:{host_name}:MCP:OPCUA_Client" # Certificate name that will be on server side
	#client_app_uri = f"urn:example.org:FreeOpcUa:opcua-asyncio" # Default URI FreeOpcUa library
    if (os.path.exists(cert) and os.path.exists(private_key)):
        logger.info("Own self-signed certificates already created")
    else:
        logger.info("Creating self-signed certificates for the client: " + client_app_uri)
        logger.warning("You must trust client certificate on server and re-run this test!")
	# Create self-signed certificate for this client
    await setup_self_signed_certificate(private_key,
                                      cert,
                                      client_app_uri,
                                      host_name,
                                      [ExtendedKeyUsageOID.CLIENT_AUTH],
                                      {
                                        'countryName': 'XX',                # TODO Country code like FI, EN, DE, FR (2 characters)
                                        'stateOrProvinceName': 'Provence',  # TODO Like Pirkanmaa, California etc.
                                        'localityName': 'TEST',             # TODO Like city Tampere, Berlin, London
                                        'comment': "OPCUA for MCP",         # TODO
                                        'organizationName': "ACME",         # TODO Like Project XXX, RTD, etc.
                                      })
    logger.info(f"Certificate saved (DER): {cert}")
    
    # Save certificate in PEM format (text) as well
    cert_pem_path = str(cert).replace('.der', '.pem')
    certificate = await load_certificate(cert)
    with open(cert_pem_path, "wb") as f:
        f.write(certificate.public_bytes(serialization.Encoding.PEM))
    logger.info(f"Certificate (PEM) saved: {cert_pem_path}")
    logger.info(f"Private key (PEM) saved: {str(private_key)}")



if __name__ == "__main__":
    cwd = os.getcwd()
    print("Running MCP Server for OPC UA: " + str(cwd))
    try:
        if len(sys.argv)==2 and sys.argv[1] == "test":
            print("Running MCP Server for OPC UA in test mode!")
            app.run(transport="stdio")
        else:
            print("Running MCP Server for OPC UA")
            app.run()
            app.request_context.session.send_log_message(level="info", data="MCP Server running...")

    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: " + str(e))
        raise
