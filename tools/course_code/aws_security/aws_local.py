"""Run boto3 against moto's in-memory AWS. No AWS account, network or cost is involved."""
import os
import warnings

os.environ.update(AWS_ACCESS_KEY_ID='testing', AWS_SECRET_ACCESS_KEY='testing', AWS_SESSION_TOKEN='testing',
                  AWS_DEFAULT_REGION='eu-west-2')
warnings.filterwarnings('ignore')

import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402

REGION = 'eu-west-2'


def clients(*names):
    return [boto3.client(n, region_name=REGION) for n in names]
