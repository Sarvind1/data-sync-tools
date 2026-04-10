print("Importing DynamoDB Client")

from src.main.clients.wrappers import *
import boto3


class DynamoDBClient:
    def __init__(self, table_name = None):
        self.dynamodb = boto3.resource('dynamodb')
        if table_name:
            self.initialize_table(table_name)

    def initialize_table(self, table_name):
        self.table = self.dynamodb.Table(table_name)

    def query_data(self, key_condition_expression, filter_expression=None, index_name=None, projection_expression=None):
        try:
            query_params = {
                'KeyConditionExpression': key_condition_expression,
            }
            if index_name:
                query_params['IndexName'] = index_name
            if filter_expression:
                query_params['FilterExpression'] = filter_expression
            if projection_expression:
                query_params['ProjectionExpression'] = projection_expression

            response = self.table.query(**query_params)
            items = response.get('Items', [])
            if response.get('LastEvaluatedKey',0) != 0:
                while response.get('LastEvaluatedKey',0) != 0:
                    query_params['ExclusiveStartKey'] = response['LastEvaluatedKey']
                    response = self.table.query(**query_params)
                    items.extend(response.get('Items', []))
        except Exception as e:
            raise DynamoDBError(f"{e}")

        return items

    def query_data_w_pagination(self, key_condition_expression, filter_expression=None, index_name=None, projection_expression=None, offset = None, limit = 100):
        try:
            query_params = {
                'KeyConditionExpression': key_condition_expression,
            }
            if index_name:
                query_params['IndexName'] = index_name
            if filter_expression:
                query_params['FilterExpression'] = filter_expression
            if projection_expression:
                query_params['ProjectionExpression'] = projection_expression
            if offset:
                query_params['ExclusiveStartKey'] = offset
            if limit:
                query_params['Limit'] = limit
            response = self.table.query(**query_params)
            items = response.get('Items', [])
            offset = response.get('LastEvaluatedKey')
            while len(items) < limit and offset:
                query_params['ExclusiveStartKey'] = offset
                response = self.table.query(**query_params)
                items.extend(response.get('Items', []))
                offset = response.get('LastEvaluatedKey')

            if len(items) > limit:
                items = items[:limit]
                offset = items[-1]


        except Exception as e:
            raise DynamoDBError(f"{e}")
        #
        return items, offset

    def scan_data(self, filter_expression=None, index_name=None, projection_expression=None):
        try:
            scan_params = {}
            if index_name:
                scan_params['IndexName'] = index_name
            if filter_expression:
                scan_params['FilterExpression'] = filter_expression
            if projection_expression:
                scan_params['ProjectionExpression'] = projection_expression

            response = self.table.scan(**scan_params)
            items = response.get('Items', [])
            if response.get('LastEvaluatedKey',0) != 0:
                while response.get('LastEvaluatedKey',0) != 0:
                    scan_params['ExclusiveStartKey'] = response['LastEvaluatedKey']
                    response = self.table.scan(**scan_params)
                    items.extend(response.get('Items', []))
        except Exception as e:
            raise DynamoDBError(f"{e}")
        #
        return items

    def scan_data_w_pagination(self, filter_expression=None, index_name=None, projection_expression=None, offset = None, limit = 100):
        try:
            scan_params = {}
            if index_name:
                scan_params['IndexName'] = index_name
            if filter_expression:
                scan_params['FilterExpression'] = filter_expression
            if projection_expression:
                scan_params['ProjectionExpression'] = projection_expression
            if offset:
                scan_params['ExclusiveStartKey'] = offset
            if limit:
                scan_params['Limit'] = limit

            response = self.table.scan(**scan_params)
            items = response.get('Items', [])
            offset = response.get('LastEvaluatedKey')
        except Exception as e:
            raise DynamoDBError(f"{e}")
        #
        return items, offset



    def update_data(self, key, attribute_updates):
        for k,v in attribute_updates.items():
            attribute_updates[k] = {'Value': v, 'Action': 'PUT'}

        try:
            self.table.update_item(
                Key=key,
                AttributeUpdates=attribute_updates
            )

        except Exception as e:
            raise DynamoDBError(f"{e}")

    def put_data(self, item):
        try:
            self.table.put_item(
                Item=item
            )
        except Exception as e:
            raise DynamoDBError(f"{e}")