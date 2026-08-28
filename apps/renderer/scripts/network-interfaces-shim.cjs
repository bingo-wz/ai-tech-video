const os = require('node:os');

const nativeNetworkInterfaces = os.networkInterfaces.bind(os);

os.networkInterfaces = () => {
  try {
    return nativeNetworkInterfaces();
  } catch (error) {
    if (!error || error.code !== 'ERR_SYSTEM_ERROR') {
      throw error;
    }

    return {
      loopback: [
        {
          address: '127.0.0.1',
          netmask: '255.0.0.0',
          family: 'IPv4',
          mac: '00:00:00:00:00:00',
          internal: true,
          cidr: '127.0.0.1/8',
        },
      ],
    };
  }
};
