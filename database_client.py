""" This module contains the DynamoDBClient class for interacting with AWS DynamoDB."""
import boto3

class DynamoDBError(Exception):
    """Exception raised for errors in the DynamoDBClient class."""
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)

class DynamoDBClient:
    """A client for interacting with AWS DynamoDB."""
    def __init__(self, table_name = None):
        """Initializes the DynamoDB resource and optionally sets the table."""
        self.dynamodb = boto3.resource('dynamodb')
        if table_name:
            self.initialize_table(table_name)

    def initialize_table(self, table_name):
        """Sets the table to interact with."""
        self.table = self.dynamodb.Table(table_name)

    def query_data(self,
                   key_condition_expression,
                   filter_expression=None,
                   index_name=None,
                   projection_expression=None):
        """Queries data from the table based on the provided expressions and index."""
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
        # print(items)
        return items

    def query_data_w_pagination(self, key_condition_expression,
                                filter_expression=None,
                                index_name=None,
                                projection_expression=None,
                                offset = None,
                                limit = 100):
        """Queries data from the table with pagination."""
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

            response = self.table.query(**query_params)
            items = response.get('Items', [])
            offset = response.get('LastEvaluatedKey')

            if len(items) > limit:
                items = items[:limit]
                offset = items[-1]
            elif len(items) == limit:
                pass
            else:
                while len(items) < limit and offset:
                    query_params['ExclusiveStartKey'] = offset
                    response = self.table.query(**query_params)
                    items.extend(response.get('Items', []))
                    offset = response.get('LastEvaluatedKey')
                    print("Offset: ", offset, "Length: ", len(items))

            if len(items) > limit:
                items = items[:limit]
                offset = items[-1]

        except Exception as e:
            raise DynamoDBError(f"{e}") from e
        return items, offset

    def scan_data(self, filter_expression=None, index_name=None, projection_expression=None):
        """Scans data from the table based on the provided expressions and index."""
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
            raise DynamoDBError(f"{e}") from e
        return items

    def scan_data_w_pagination(self,
                               filter_expression=None,
                               index_name=None,
                               projection_expression=None,
                               offset = None,
                               limit = 100):
        """Scans data from the table with pagination."""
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
            raise DynamoDBError(f"{e}") from e

        return items, offset

    def update_data(self, key, attribute_updates, action_dict = None):
        """Updates data in the table based on the provided key and attribute updates."""
        for k,v in attribute_updates.items():
            attribute_updates[k] = {'Value': v, 'Action': 'PUT'}
            if action_dict:
                if k in action_dict:
                    attribute_updates[k] = {'Value': v, 'Action': action_dict[k]}

        try:
            self.table.update_item(
                Key=key,
                AttributeUpdates=attribute_updates
            )

        except Exception as e:
            raise DynamoDBError(f"{e}") from e

    def put_data(self, item):
        """Puts an item into the table."""
        try:
            self.table.put_item(
                Item=item
            )
        except Exception as e:
            raise DynamoDBError(f"{e}") from e

    def delete_data(self, key):
        """Deletes an item from the table based on the provided key."""
        try:
            self.table.delete_item(
                Key = key
            )
        except Exception as e:
            raise DynamoDBError(f"{e}") from e
