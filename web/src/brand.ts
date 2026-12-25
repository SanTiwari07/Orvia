import config from '../../brand/brand.json';
import appIcon from '../../brand/logo-app-icon.svg';
import main from '../../brand/logo-main.svg';
import onDark from '../../brand/logo-on-dark.svg';
import oneColour from '../../brand/logo-one-colour.svg';

/** The product name lives in brand/brand.json, which the server will read too. */
export const brand = { name: config.name, logo: { main, onDark, oneColour, appIcon } };
